\
from __future__ import annotations
import os, csv, yaml, re, datetime, logging
from typing import Dict, List, Tuple, Optional
from pydantic import BaseModel, Field, ValidationError

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

def setup_logger(name: str, filename: str) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler(os.path.join(LOG_DIR, filename), encoding="utf-8")
    sh = logging.StreamHandler()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    fh.setFormatter(fmt)
    sh.setFormatter(fmt)
    if not logger.handlers:
        logger.addHandler(fh)
        logger.addHandler(sh)
    return logger

process_logger = setup_logger("process", "process_log.csv")
delivery_logger = setup_logger("delivery", "delivery_log.csv")

class EmailConfig(BaseModel):
    enabled: bool = False
    smtp_host: str
    smtp_port: int = 587
    use_tls: bool = True
    username: str
    password: str
    subject_template: str = "Enhanced Resume – {candidate}"
    body_template_path: str
    recipients: List[str] = Field(default_factory=list)

class DeliveryConfig(BaseModel):
    attach_pdf: bool = False

class ProcessingConfig(BaseModel):
    parallel_workers: int = 4

class AppConfig(BaseModel):
    email: EmailConfig
    delivery: DeliveryConfig
    processing: ProcessingConfig

def load_yaml(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def load_config(cfg_path: str) -> AppConfig:
    data = load_yaml(cfg_path)
    return AppConfig(**data)

def ensure_sample_inputs(root: str) -> None:
    # Copy sample techstacks/mapping if empty
    tech_csv = os.path.join(root, "input", "techstacks", "techstacks.csv")
    map_csv = os.path.join(root, "input", "mapping", "map.csv")
    if not os.path.exists(tech_csv):
        sample_path = os.path.join(root, "sample", "techstacks.csv")
        if os.path.exists(sample_path):
            import shutil
            shutil.copyfile(sample_path, tech_csv)
    if not os.path.exists(map_csv):
        sample_path = os.path.join(root, "sample", "map.csv")
        if os.path.exists(sample_path):
            import shutil
            shutil.copyfile(sample_path, map_csv)

def load_techstacks(csv_path: str) -> Dict[str, List[str]]:
    out = {}
    with open(csv_path, newline='', encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            set_name = row["set_name"].strip()
            points = [row["p1a"], row["p1b"], row["p2a"], row["p2b"], row["p3a"], row["p3b"]]
            out[set_name] = [p.strip() for p in points]
    return out

def load_mapping(csv_path: str) -> Dict[str, str]:
    out = {}
    with open(csv_path, newline='', encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            out[row["resume_filename"].strip()] = row["set_name"].strip()
    return out

def split_into_groups(six_points: List[str]) -> List[List[str]]:
    if len(six_points) != 6:
        raise ValueError("Each tech stack must have exactly 6 points")
    return [six_points[0:2], six_points[2:4], six_points[4:6]]

def timestamp() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
