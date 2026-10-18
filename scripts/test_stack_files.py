"""Private TEST files; descriptor-relative, no-follow operations on POSIX.

Windows pins ancestor directories with handles denying delete/rename and rejects
reparse points. The operator and the fixture UID are trusted writers, not hostile
principals. Docker administrators and compromised same-user processes are excluded.
"""

from __future__ import annotations

import contextlib
import os
import stat
from pathlib import Path
from uuid import uuid4


def checked(info, directory=False):
    if (getattr(info, "st_file_attributes", 0) & 0x400) or stat.S_ISLNK(info.st_mode):
        raise ValueError("Redirected TEST filesystem object")
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise ValueError("Unexpected TEST filesystem object")
    if not directory and info.st_nlink != 1:
        raise ValueError("Hard-linked TEST evidence")


def windows_open(path, directory=False, create=False, write=False):
    import ctypes
    import msvcrt
    from ctypes import wintypes

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    api.CreateFileW.restype = wintypes.HANDLE
    access = 0x80 if directory else (0xC0000000 if write else 0x80000000)
    handle = api.CreateFileW(
        str(path),
        access,
        3,
        None,
        4 if create else 3,
        0x00200000 | (0x02000000 if directory else 0),
        None,
    )
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    fd = msvcrt.open_osfhandle(handle, os.O_BINARY | (os.O_RDWR if write else os.O_RDONLY))
    try:
        checked(os.fstat(fd), directory)
    except BaseException:
        os.close(fd)
        raise
    return fd


@contextlib.contextmanager
def parent(path: Path):
    path = path.absolute()
    if ".." in path.parts:
        raise ValueError("Non-canonical TEST path")
    handles = []
    try:
        current = Path(path.anchor)
        if os.name == "nt":
            handles.append(windows_open(current, directory=True))
            for part in path.parts[1:-1]:
                current /= part
                handles.append(windows_open(current, directory=True))
        else:
            handles.append(os.open(current, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW))
            for part in path.parts[1:-1]:
                handles.append(
                    os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=handles[-1])
                )
        yield path, handles[-1]
    finally:
        for fd in reversed(handles):
            os.close(fd)


def read(path: Path, limit=1_000_000) -> bytes:
    with parent(path) as (absolute, directory):
        fd = (
            windows_open(absolute)
            if os.name == "nt"
            else os.open(
                absolute.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory
            )
        )
        with os.fdopen(fd, "rb") as stream:
            checked(os.fstat(stream.fileno()))
            data = stream.read(limit + 1)
            if len(data) > limit:
                raise ValueError("TEST file exceeds bound")
            return data


def mkdir(path: Path, exist_ok=False) -> None:
    with parent(path) as (absolute, directory):
        try:
            if os.name == "nt":
                absolute.mkdir(mode=0o700)
            else:
                os.mkdir(absolute.name, mode=0o700, dir_fd=directory)
        except FileExistsError:
            if not exist_ok:
                raise
        with parent(absolute / "placeholder"):
            checked(absolute.stat(), directory=True)


def atomic_write(path: Path, data: bytes, limit=1_000_000) -> None:
    if len(data) > limit:
        raise ValueError("TEST file exceeds bound")
    with parent(path) as (absolute, directory):
        try:
            info = (
                absolute.lstat()
                if os.name == "nt"
                else os.stat(absolute.name, dir_fd=directory, follow_symlinks=False)
            )
            checked(info)
        except FileNotFoundError:
            pass
        temporary = ".pending-" + uuid4().hex
        location = absolute.parent / temporary if os.name == "nt" else temporary
        kwargs = {} if os.name == "nt" else {"dir_fd": directory}
        mode = 0o660 if absolute.parent.name == "evidence" else 0o600
        fd = os.open(location, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode, **kwargs)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                if os.name != "nt" and absolute.name == "manifest.json" and os.getuid() != 10001:
                    # The read-only container bind needs just this named reader.
                    import ctypes

                    library = ctypes.CDLL("libacl.so.1", use_errno=True)
                    library.acl_from_text.argtypes = [ctypes.c_char_p]
                    library.acl_from_text.restype = ctypes.c_void_p
                    library.acl_set_fd.argtypes = [ctypes.c_int, ctypes.c_void_p]
                    library.acl_free.argtypes = [ctypes.c_void_p]
                    acl = library.acl_from_text(b"u::rw-,u:10001:r--,g::---,m::r--,o::---")
                    if not acl:
                        raise OSError("Manifest reader ACL unavailable")
                    try:
                        if library.acl_set_fd(stream.fileno(), acl) != 0:
                            raise OSError("Manifest reader ACL failed")
                    finally:
                        library.acl_free(acl)
                os.fsync(stream.fileno())
            if os.name == "nt":
                os.replace(location, absolute)
            else:
                os.replace(temporary, absolute.name, src_dir_fd=directory, dst_dir_fd=directory)
                os.fsync(directory)
        finally:
            try:
                os.unlink(location, **kwargs)
            except FileNotFoundError:
                pass


def append_bounded(path: Path, data: bytes, limit: int) -> None:
    with parent(path) as (absolute, directory):
        fd = (
            windows_open(absolute, create=True, write=True)
            if os.name == "nt"
            else os.open(
                absolute.name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o660, dir_fd=directory
            )
        )
        with os.fdopen(fd, "r+b", buffering=0) as stream:
            checked(os.fstat(fd))
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(fd, fcntl.LOCK_EX)
            # The open descriptor and lock cover both size check and full append.
            try:
                if os.fstat(fd).st_size + len(data) <= limit:
                    stream.seek(0, 2)
                    stream.write(data)
            finally:
                stream.seek(0)
                if os.name == "nt":
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_UN)
