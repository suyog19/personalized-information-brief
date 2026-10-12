"""One explicit evidence-gap recovery diagnostic; not a fourth comparison arm."""
import json

from pilot import ROOT, Ledger, Pilot, sha


class Recovery(Pilot):
    def model(self, messages, role):
        if role == "researcher" and not self.decisions:
            feedback = json.loads((ROOT / "repair-feedback.json").read_text())
            messages.append({"role": "user", "content": "A prior investigation was challenged by an operator evidence audit. Resolve only this gap within the unchanged accepted intent and existing bounds: " + json.dumps(feedback)})
        return super().model(messages, role)


def main():
    config = json.loads((ROOT / "repair-configuration.json").read_text())
    for filename, expected in config["pins"].items():
        if sha((ROOT / filename).read_bytes()) != expected:
            raise ValueError("recovery input drift")
    intents = json.loads((ROOT / "intents.json").read_text())
    admission = json.loads((ROOT / "admission.json").read_text())
    if admission["state"] != "ADMITTED" or "SF-01" not in admission["admitted_cases"]:
        raise ValueError("recovery not admitted")
    with Ledger() as ledger:
        run = Recovery(ledger, "SF-01-C-recovery", "smoke")
        result = run.run_research(intents["SF-01"], "C", admission)
        print(json.dumps({k: result[k] for k in ("run", "providers", "searches", "source_inspections", "proposal", "evaluation", "elapsed_seconds", "budget_exposure_after_usd")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
