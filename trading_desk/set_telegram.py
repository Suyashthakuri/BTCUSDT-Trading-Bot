"""Save the Telegram bot token for the desk, check it, and send a test message.
   & "C:\\Users\\AceKhandThakuri\\AppData\\Local\\Python\\bin\\python.exe" set_telegram.py
The token is typed into a hidden prompt (nothing shows while you paste: that is normal), checked, saved as the
Windows user setting TELEGRAM_TOKEN (the same place setx saves to), and tested. It is never printed or written to a file."""
import getpass, re, sys, ctypes, winreg
import requests


def save(name, value):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, None)   # tell Windows the settings changed


def current(name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k: return winreg.QueryValueEx(k, name)[0]
    except FileNotFoundError: return None


def main():
    print("Paste the WHOLE token from @BotFather (number, colon, long part), then press Enter.")
    print("Nothing appears while you paste - that is normal. Right-click pastes in this terminal.")
    t = getpass.getpass("Token: ").strip().strip('"').strip("'").strip("<>").strip()
    if not re.fullmatch(r"\d{6,12}:[A-Za-z0-9_-]{30,}", t):
        print(f"That doesn't look like a whole token: got {len(t)} characters, {t.count(':')} colon(s). "
              "A token is about 46 characters: digits, one colon, then a long part. Nothing was saved. Try again.")
        sys.exit(1)
    me = requests.get(f"https://api.telegram.org/bot{t}/getMe", timeout=20)
    if not me.ok:
        print("Telegram does not accept this token (it may have been revoked: use the newest one from BotFather). Nothing was saved.")
        sys.exit(1)
    print(f"Token OK: it belongs to @{me.json()['result']['username']}.")
    chat = current("TELEGRAM_CHAT_ID") or input("Your chat ID (from @userinfobot): ").strip()
    r = requests.post(f"https://api.telegram.org/bot{t}/sendMessage",
                      data={"chat_id": chat, "text": "Trading desk test: Telegram alerts are working."}, timeout=20)
    if not r.ok:
        print(f"Token is fine but the message failed ({r.json().get('description')}). "
              "Open t.me/Staticknife_bot, press Start, send 'hi', and run this again. Nothing was saved.")
        sys.exit(1)
    save("TELEGRAM_TOKEN", t); save("TELEGRAM_CHAT_ID", chat)
    print("Saved, and a test message was sent - check your phone.")
    print("Now close VS Code completely, reopen it, and start the desk; its first line should say 'Telegram alerts: ON'.")


if __name__ == "__main__":
    main()
