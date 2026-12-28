"""Notification channels: email (SMTP), Telegram, and console summary."""
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import requests

import config


def _fmt_money_cr(x):
    return f"{x:,.0f}" if x is not None else "n/a"


def render_alert_text(alerts, news_map=None):
    companies = (news_map or {}).get("companies") or {}
    lines = []
    for r in alerts:
        line = (
            f"- {r.get('name') or r.get('symbol')} ({r.get('symbol')})  "
            f"tier {r.get('tier')} | score {r.get('composite')} | Q{r.get('quality')} "
            f"V{r.get('valuation')} O{r.get('owner')} "
            f"| mcap Rs{_fmt_money_cr(r.get('mcap_cr'))}Cr | PE {r.get('pe')} | "
            f"ROE {r.get('roe')}% | D/E {r.get('de')} | why: {r.get('alert_reason')}"
        )
        items = companies.get(r.get("symbol")) or []
        if items:
            top = next((i for i in items if i.get("tag") == "risk"), items[0])
            line += f"\n  news: {top.get('title')} ({top.get('source')})"
        lines.append(line)
    return "\n".join(lines)


def send_email(subject, html_body, text_body):
    if not (config.SMTP_HOST and config.SMTP_USER and config.SMTP_PASS and config.EMAIL_TO):
        return False, "email not configured"
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = config.EMAIL_FROM
    msg["To"] = ", ".join(config.EMAIL_TO)
    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))
    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as server:
            server.starttls(context=ctx)
            server.login(config.SMTP_USER, config.SMTP_PASS)
            server.sendmail(config.EMAIL_FROM, config.EMAIL_TO, msg.as_string())
        return True, "sent"
    except Exception as exc:  # noqa: BLE001
        return False, f"email error: {type(exc).__name__}: {exc}"


def send_telegram(text):
    if not (config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID):
        return False, "telegram not configured"
    try:
        url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
        # Telegram caps a message at 4096 chars; chunk if needed.
        chunks = [text[i:i + 3900] for i in range(0, len(text), 3900)] or [text]
        for chunk in chunks:
            resp = requests.post(url, json={"chat_id": config.TELEGRAM_CHAT_ID,
                                            "text": chunk, "disable_web_page_preview": True},
                                 timeout=20)
            if resp.status_code != 200:
                return False, f"telegram HTTP {resp.status_code}"
        return True, "sent"
    except Exception as exc:  # noqa: BLE001
        return False, f"telegram error: {type(exc).__name__}: {exc}"


def notify_all(alerts, html_body, text_body, subject):
    results = {}
    ok, msg = send_email(subject, html_body, text_body)
    results["email"] = (ok, msg)
    ok2, msg2 = send_telegram(text_body)
    results["telegram"] = (ok2, msg2)
    return results
