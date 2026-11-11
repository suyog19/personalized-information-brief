"""Independent operator-owned POSIX witness. Never restore this with application data."""

import importlib
import json
import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from pib.runtime.policy import fingerprint
from pib.tools.source_policy import (
    GrantVersion,
    PolicyState,
    PolicyTransition,
    PolicyUnavailable,
    SourcePolicyAuthority,
)


class FileSourcePolicyWitness:
    def __init__(self, directory: Path, authority: SourcePolicyAuthority | None) -> None:
        self.directory, self._authority = directory, authority

    @property
    def authority(self) -> SourcePolicyAuthority:
        if self._authority is None:
            raise PolicyUnavailable("Independent source-policy disposition required")
        return self._authority

    @classmethod
    def discover(
        cls, directory: Path, expected: SourcePolicyAuthority | None = None
    ) -> "FileSourcePolicyWitness":
        # Discovery reads operator-protected metadata, never infers legacy from SQL/config absence.
        probe = cls(directory, None)
        try:
            authority = SourcePolicyAuthority.model_validate(probe._read("descriptor.json"))
        except ValueError as error:
            raise PolicyUnavailable("Independent source-policy descriptor invalid") from error
        if expected is not None and authority != expected:
            raise PolicyUnavailable("Source-policy descriptor differs from protected binding")
        return cls(directory, authority)

    @staticmethod
    def _sync(directory: Path) -> None:
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def _root(self) -> None:
        if os.name != "posix" or not self.directory.is_absolute():
            raise PolicyUnavailable("Source-policy witness requires protected POSIX storage")
        for p in (self.directory, *self.directory.parents):
            if p.is_symlink():
                raise PolicyUnavailable("Symlinked witness storage")
            try:
                parent = p.stat()
            except OSError as error:
                raise PolicyUnavailable("Independent source-policy storage unavailable") from error
            # A protected leaf under a replaceable ancestor is not protected.
            # Root-owned sticky temporary roots preserve their root-owned children.
            if (
                not stat.S_ISDIR(parent.st_mode)
                or parent.st_uid != 0
                or (
                    stat.S_IMODE(parent.st_mode) & 0o022
                    and not (p != self.directory and parent.st_mode & stat.S_ISVTX)
                )
            ):
                raise PolicyUnavailable("Replaceable witness storage ancestry")
        try:
            info = self.directory.stat()
        except OSError as error:
            raise PolicyUnavailable("Independent source-policy storage unavailable") from error
        if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o027:
            raise PolicyUnavailable("Operator-owned witness directory required")

    def _read(self, name: str) -> dict[str, Any]:
        self._root()
        try:
            fd = os.open(self.directory / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "r", encoding="utf-8") as stream:
                info = os.fstat(stream.fileno())
                if (
                    not stat.S_ISREG(info.st_mode)
                    or info.st_uid != 0
                    or info.st_nlink != 1
                    or stat.S_IMODE(info.st_mode) & 0o027
                    or info.st_size > 16777216
                ):
                    raise PolicyUnavailable("Unsafe witness file")
                value = json.load(stream)
            if not isinstance(value, dict):
                raise ValueError("Invalid witness envelope")
            return value
        except (OSError, ValueError) as error:
            raise PolicyUnavailable("Source-policy witness unavailable") from error

    def _write(self, name: str, value: dict[str, Any], *, replace: bool = False) -> None:
        self._root()
        if os.geteuid() != 0:
            raise PolicyUnavailable("Only installation operator may advance source authority")
        target = self.directory / name
        temporary = target.with_suffix(".writing")
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o640)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                os.fchown(stream.fileno(), 0, self.directory.stat().st_gid)
                json.dump(value, stream, sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            if not replace and target.exists():
                raise PolicyUnavailable("Witness identity already exists")
            os.replace(temporary, target)
            self._sync(self.directory)
        finally:
            if temporary.exists():
                temporary.unlink()

    def initialize(self) -> None:
        """Explicit operator enrollment preparation; never called by normal startup."""
        self._root()
        if any(self.directory.iterdir()):
            raise PolicyUnavailable("Refuse to reset existing control storage")
        self._write("descriptor.json", self.authority.model_dump(mode="json"))
        self._write("head.json", {"epoch": 0, "digest": None, "transition": None})
        fd = os.open(self.directory / "guard", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o640)
        try:
            os.fchown(fd, 0, self.directory.stat().st_gid)
            os.fsync(fd)
        finally:
            os.close(fd)
        self._sync(self.directory)

    @contextmanager
    def guard(self, *, exclusive: bool = False) -> Iterator[None]:
        self._root()
        fcntl: Any = importlib.import_module("fcntl")

        try:
            fd = os.open(self.directory / "guard", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                info = os.fstat(fd)
                if (
                    not stat.S_ISREG(info.st_mode)
                    or info.st_uid != 0
                    or info.st_nlink != 1
                    or stat.S_IMODE(info.st_mode) & 0o027
                ):
                    raise PolicyUnavailable("Unsafe witness guard")
                fcntl.flock(fd, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
                if self._read("descriptor.json") != self.authority.model_dump(mode="json"):
                    raise PolicyUnavailable("Wrong witness installation/programme")
                yield
            finally:
                os.close(fd)
        except OSError as error:
            raise PolicyUnavailable("Source-policy witness guard unavailable") from error

    def pending(self) -> PolicyTransition | None:
        if not (self.directory / "pending.json").exists():
            return None
        try:
            return PolicyTransition.model_validate(self._read("pending.json"))
        except ValueError as error:
            raise PolicyUnavailable("Invalid prepared source policy") from error

    def verify(self, state: PolicyState | None, authority: SourcePolicyAuthority) -> None:
        if authority != self.authority or self.pending() is not None:
            raise PolicyUnavailable("Source-policy transition pending")
        head = self._read("head.json")
        expected = {
            "epoch": state.epoch if state else 0,
            "digest": state.digest if state else None,
            "transition": state.transition_id if state else None,
        }
        if head != expected:
            raise PolicyUnavailable("Restored or conflicting source-policy state")
        if state is not None:
            receipt = PolicyTransition.model_validate(self._read(state.transition_id + ".json"))
            if receipt.state != state:
                raise PolicyUnavailable("Source-policy control history differs")

    def prepare(self, transition: PolicyTransition) -> None:
        if transition.state.authority != self.authority or self.pending() is not None:
            raise PolicyUnavailable("Source-policy prepare conflict")
        head = self._read("head.json")
        if head["digest"] != transition.previous_digest:
            raise PolicyUnavailable("Source-policy predecessor differs")
        for rule in transition.state.policy.rules:
            version = rule.version
            name = "grant-" + fingerprint(version.grant.rights_ref) + ".json"
            if (self.directory / name).exists():
                if self.archived(version.grant.rights_ref) != version:
                    raise PolicyUnavailable("Archived grant collision")
            else:
                self._write(
                    name, {"digest": version.digest, "body": version.model_dump(mode="json")}
                )
        self._write("pending.json", transition.model_dump(mode="json"))

    def committed(self, transition: PolicyTransition) -> None:
        if self.pending() != transition:
            raise PolicyUnavailable("Source-policy prepared identity differs")
        name = transition.state.transition_id + ".json"
        body = transition.model_dump(mode="json")
        if (self.directory / name).exists():
            if fingerprint(self._read(name)) != fingerprint(body):
                raise PolicyUnavailable("Immutable control receipt differs")
        else:
            self._write(name, body)
        self._write(
            "head.json",
            {
                "epoch": transition.state.epoch,
                "digest": transition.state.digest,
                "transition": transition.state.transition_id,
            },
            replace=True,
        )
        (self.directory / "pending.json").unlink()
        self._sync(self.directory)

    def history(self) -> tuple[PolicyTransition, ...]:
        """Operator reconciliation only; serving does not scan history."""
        receipts = []
        for path in self.directory.glob("*.json"):
            if len(path.stem) == 64:
                receipts.append(PolicyTransition.model_validate(self._read(path.name)))
        return tuple(sorted(receipts, key=lambda r: r.state.epoch))

    def state(self) -> PolicyState | None:
        if self.pending() is not None:
            raise PolicyUnavailable("Source-policy transition pending")
        head = self._read("head.json")
        if head == {"epoch": 0, "digest": None, "transition": None}:
            return None
        transition_id = head.get("transition")
        if (
            not isinstance(transition_id, str)
            or len(transition_id) != 64
            or any(c not in "0123456789abcdef" for c in transition_id)
        ):
            raise PolicyUnavailable("Invalid source-policy head")
        result = PolicyTransition.model_validate(self._read(transition_id + ".json")).state
        self.verify(result, self.authority)
        return result

    def archived(self, rights_ref: str) -> GrantVersion:
        result = self.archived_key(fingerprint(rights_ref))
        if result.grant.rights_ref != rights_ref:
            raise PolicyUnavailable("Archived reference differs")
        return result

    def archived_key(self, key: str) -> GrantVersion:
        if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
            raise PolicyUnavailable("Invalid source archive key")
        archived = self._read("grant-" + key + ".json")
        result = GrantVersion.model_validate(archived.get("body"))
        if fingerprint(result.grant.rights_ref) != key or result.digest != archived.get("digest"):
            raise PolicyUnavailable("Archived reference differs")
        return result
