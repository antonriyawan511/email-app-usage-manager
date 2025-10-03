# Email App Usage Manager

Simple local GUI tool (Tkinter + customtkinter) to store email/password entries with per-account app toggles. Data is encrypted on disk using AES-GCM. This repository contains a single script:

- `EMAILUSE copy.py` — main application script.

Usage
1. Install dependencies listed in `requirements.txt`.
2. Run `python "EMAILUSE copy.py"`.

Security
- Data is stored in `accounts_secure.bin` encrypted with a password you set on first run.
- Keep a backup of the salt and encrypted file if you want to move data to another machine.

Developer: antonimous
Contact: antonriyawan511@gmail.com
