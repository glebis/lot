---
name: lot-doctor
description: System diagnostic — checks skill dependencies, data integrity, config validity. Delegates to scripts/lot_doctor.py. Triggers on "/lot doctor", "check my setup", "what's installed".
---

# lot-doctor

Run the diagnostic script and present results. Delegates to `lot_doctor.py`.

## When to use

- `/lot doctor` — full diagnostic
- After plugin install to verify dependencies
- When something isn't working

## What you do

1. Locate the script: find `lot_doctor.py` in the plugin's `scripts/` directory. The plugin is installed at the path where this SKILL.md lives — go up two levels from this file to find `scripts/lot_doctor.py`.

2. Run it:
```bash
python3 {plugin_path}/scripts/lot_doctor.py --data-dir {lot_data_path}
```

If `lot-data/` location is unknown, try the current working directory first (`./lot-data/`), then check `config.md` for `vault_path`.

3. Present the output to the user as-is — the script already formats it nicely.

4. If there are issues, offer specific fixes:
   - Missing directories → "Run `/lot onboard` to set up"
   - Missing skills → "These are optional. Install them from their repos if you want the features they enable."
   - Invalid config → "Run `/lot config reset` to fix"
   - Data integrity issues → "Run `/lot audit quick` to investigate"

## What you do NOT do

- Do not try to install missing skills automatically
- Do not modify config or data — just diagnose
