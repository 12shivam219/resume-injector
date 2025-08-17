\
from __future__ import annotations
import os, smtplib, mimetypes
from email.message import EmailMessage
from typing import List
from .utils import EmailConfig, delivery_logger

def _render_body(template_path: str, **kwargs) -> str:
    with open(template_path, "r", encoding="utf-8") as f:
        return f.read().format(**kwargs)

def send_email_with_attachments(cfg: EmailConfig, subject: str, body: str, attachments: List[str]) -> None:
    msg = EmailMessage()
    msg["From"] = cfg.username
    msg["To"] = ", ".join(cfg.recipients)
    msg["Subject"] = subject
    msg.set_content(body)

    for path in attachments:
        ctype, encoding = mimetypes.guess_type(path)
        if ctype is None or encoding is not None:
            ctype = "application/octet-stream"
        maintype, subtype = ctype.split("/", 1)
        with open(path, "rb") as f:
            msg.add_attachment(f.read(), maintype=maintype, subtype=subtype, filename=os.path.basename(path))

    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port) as server:
        if cfg.use_tls:
            server.starttls()
        server.login(cfg.username, cfg.password)
        server.send_message(msg)

    delivery_logger.info(f"EMAIL_SENT | to={cfg.recipients} | subject={subject} | files={attachments}")
