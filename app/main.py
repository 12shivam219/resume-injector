\
from __future__ import annotations
import os, sys, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict
from tqdm import tqdm
from docx2pdf import convert as docx2pdf_convert

from .utils import (
    load_config, load_techstacks, load_mapping, split_into_groups,
    process_logger, delivery_logger, ensure_sample_inputs, timestamp
)
from .enhancer import enhance_resume
from .emailer import send_email_with_attachments

ROOT = os.path.dirname(os.path.dirname(__file__))
INPUT_RESUMES = os.path.join(ROOT, "input", "resumes")
INPUT_TECH = os.path.join(ROOT, "input", "techstacks", "techstacks.csv")
INPUT_MAP = os.path.join(ROOT, "input", "mapping", "map.csv")
OUTPUT_DIR = os.path.join(ROOT, "output")
CONFIG_PATH = os.path.join(ROOT, "config.yaml")

def _list_resumes() -> List[str]:
    return [f for f in os.listdir(INPUT_RESUMES) if f.lower().endswith(".docx")]

def _safe_name(fname: str) -> str:
    return os.path.splitext(os.path.basename(fname))[0]

def enhance_all() -> List[str]:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    tech = load_techstacks(INPUT_TECH)
    mapping = load_mapping(INPUT_MAP)
    resumes = _list_resumes()

    outputs: List[str] = []

    def worker(resume_name: str) -> str:
        try:
            set_name = mapping[resume_name]
            six_points = tech[set_name]
        except KeyError as e:
            raise RuntimeError(f"Mapping/tech set missing for resume '{resume_name}': {e}")

        in_path = os.path.join(INPUT_RESUMES, resume_name)
        out_name = f"Enhanced_{resume_name}"
        out_path = os.path.join(OUTPUT_DIR, out_name)
        enhance_resume(in_path, six_points, out_path)
        process_logger.info(f"ENHANCED | resume={resume_name} | set={set_name} | output={out_name}")
        return out_path

    workers = int(load_config(CONFIG_PATH).processing.parallel_workers)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(worker, r): r for r in resumes if r in mapping}
        for fut in tqdm(as_completed(futures), total=len(futures), desc="Enhancing"):
            try:
                outputs.append(fut.result())
            except Exception as e:
                traceback.print_exc()
                process_logger.error(f"ENHANCE_FAIL | resume={futures[fut]} | error={e}")
    return outputs

def maybe_export_pdf(docx_paths: List[str]) -> List[str]:
    pdfs = []
    for docx_path in docx_paths:
        try:
            pdf_path = os.path.splitext(docx_path)[0] + ".pdf"
            docx2pdf_convert(docx_path, pdf_path)
            pdfs.append(pdf_path)
        except Exception as e:
            process_logger.error(f"PDF_FAIL | file={docx_path} | error={e}")
    return pdfs

def email_outputs(docx_paths: List[str]) -> None:
    cfg = load_config(CONFIG_PATH)
    if not cfg.email.enabled:
        delivery_logger.info("EMAIL_SKIPPED | reason=email.disabled")
        return
    for docx in docx_paths:
        candidate = _safe_name(os.path.basename(docx)).replace("Enhanced_", "")
        subject = cfg.email.subject_template.format(candidate=candidate)
        body = open(cfg.email.body_template_path, "r", encoding="utf-8").read().format(
            candidate=candidate, sender=cfg.email.username
        )
        attachments = [docx]
        if cfg.delivery.attach_pdf:
            pdf_path = os.path.splitext(docx)[0] + ".pdf"
            if os.path.exists(pdf_path):
                attachments.append(pdf_path)
        try:
            send_email_with_attachments(cfg.email, subject, body, attachments)
        except Exception as e:
            delivery_logger.error(f"EMAIL_FAIL | candidate={candidate} | error={e}")
        else:
            delivery_logger.info(f"EMAIL_OK | candidate={candidate} | attachments={attachments}")

def init_samples_if_needed():
    ensure_sample_inputs(ROOT)
    # Generate a minimal sample resume if none present
    if not any(name.lower().endswith(".docx") for name in os.listdir(os.path.join(ROOT, "input", "resumes"))):
        from docx import Document
        p = os.path.join(ROOT, "input", "resumes", "Shivam_Tiwari.docx")
        doc = Document()
        doc.add_heading("Shivam Tiwari", level=0)
        doc.add_heading("Projects", level=1)
        doc.add_paragraph("Real-Time Audio Transcriber")
        doc.add_paragraph("Implemented low-latency audio capture and transcription pipeline.")
        doc.add_paragraph("Bullet example:")
        b = doc.add_paragraph("Baseline bullet to copy style.")
        b.style = "List Bullet"
        doc.add_paragraph("Cross-Platform Streaming App")
        doc.add_paragraph("Built a mediasoup-based SFU for one-to-many streaming.")
        doc.add_paragraph("Tech Optimizer")
        doc.save(p)

def cli():
    import argparse
    parser = argparse.ArgumentParser(description="Resume Auto-Builder & Distribution System")
    parser.add_argument("command", choices=["run", "enhance", "email", "init"], help="Action to perform.")
    args = parser.parse_args()

    init_samples_if_needed()
    if args.command == "init":
        print("Initialized sample inputs.")
        return

    if args.command in ("run", "enhance"):
        docx_paths = enhance_all()
        cfg = load_config(CONFIG_PATH)
        if cfg.delivery.attach_pdf:
            maybe_export_pdf(docx_paths)
        if args.command == "enhance":
            print("Enhancement completed:", docx_paths)
            return
        # run = enhance + email (if enabled)
        email_outputs(docx_paths)

    elif args.command == "email":
        # Email whatever is in output/
        docx_paths = [os.path.join(OUTPUT_DIR, f) for f in os.listdir(OUTPUT_DIR) if f.lower().endswith(".docx")]
        email_outputs(docx_paths)

if __name__ == "__main__":
    cli()
