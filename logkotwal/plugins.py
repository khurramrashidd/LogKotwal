"""Loads extra attack kinds from the plugins folder. See docs/PLUGINS.md.

Plugin kinds are played only when someone asks for them by name, so they never change the
random cases or anyone's benchmark score. Only files that the owner of this copy put into the
folder are loaded: visitors cannot add any."""

from __future__ import annotations

import importlib.util
import logging

from . import ROOT, attacks

LOADED: list[str] = []


def load(folder=ROOT / "plugins") -> list[str]:
    for path in sorted(folder.glob("*.py")) if folder.is_dir() else []:
        if path.name.startswith("_") or path.stem in LOADED:
            continue
        spec = importlib.util.spec_from_file_location(f"logkotwal_plugin_{path.stem}", path)
        try:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            for attack in mod.ATTACKS:
                if attack.kind in attacks.BUILT_IN:
                    raise ValueError(f"{attack.kind} is a built-in kind")
                attacks.register(attack)
        except Exception as exc:  # noqa: BLE001 - one broken plugin must not stop the app
            logging.getLogger("logkotwal").error("Plugin %s was not loaded: %s", path.name, exc)
            continue
        LOADED.append(path.stem)
    return LOADED
