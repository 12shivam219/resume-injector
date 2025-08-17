\
from __future__ import annotations
import os, re
from typing import List, Optional, Tuple
from docx import Document
from docx.text.paragraph import Paragraph

PROJECTS_TITLES = ["projects", "project experience", "project highlights"]

def _find_heading_paragraph(doc: Document, titles=PROJECTS_TITLES) -> Optional[Paragraph]:
    # Try by text
    for p in doc.paragraphs:
        text = p.text.strip().lower()
        if text in titles:
            return p
    # Try by style name (Heading 1/2/3 with "project" keyword nearby)
    for p in doc.paragraphs:
        style = (p.style.name or "").lower() if p.style else ""
        if "heading" in style and "project" in p.text.lower():
            return p
    return None

def _is_heading(p: Paragraph) -> bool:
    try:
        return "heading" in (p.style.name or "").lower()
    except Exception:
        return False

def _is_bullet(p: Paragraph) -> bool:
    # crude check: if p.style is a list style name commonly used
    name = (p.style.name or "").lower() if p.style else ""
    return "bullet" in name or "list" in name

def _insert_bullet_after(doc: Document, after_paragraph: Paragraph, text: str) -> Paragraph:
    new_p = after_paragraph.insert_paragraph_after(text)
    # Try to copy bullet style
    if after_paragraph.style and _is_bullet(after_paragraph):
        new_p.style = after_paragraph.style
    else:
        # Find nearest bullet style above
        for prev in reversed(doc.paragraphs[: doc.paragraphs.index(after_paragraph)]):
            if _is_bullet(prev):
                new_p.style = prev.style
                break
    return new_p

def _ensure_projects_section(doc: Document) -> Paragraph:
    hp = _find_heading_paragraph(doc)
    if hp:
        return hp
    # Create new "Projects" heading at end
    end_p = doc.add_paragraph()
    end_p.text = "Projects"
    try:
        end_p.style = doc.styles["Heading 2"]
    except Exception:
        pass
    return end_p

def _collect_project_blocks(doc: Document, heading_p: Paragraph) -> List[Tuple[Paragraph, List[Paragraph]]]:
    """Return list of (title_paragraph, content_paragraphs) for each project under Projects section."""
    paragraphs = doc.paragraphs
    start_idx = paragraphs.index(heading_p) + 1
    blocks = []
    i = start_idx
    current_title = None
    current_content: List[Paragraph] = []

    while i < len(paragraphs):
        p = paragraphs[i]
        if _is_heading(p):
            # if another major heading (e.g., Work Experience), stop
            if p.text.strip().lower() not in PROJECTS_TITLES and "project" not in p.text.lower():
                break
            else:
                # heading that itself is "Projects" type—skip
                i += 1
                continue
        # heuristic: a project title is a bold-ish non-empty line or a paragraph ending with ":"
        txt = p.text.strip()
        if txt and (txt.endswith(":") or len(txt.split()) <= 10):
            # treat as a new project block if we don't have one started
            if current_title is not None:
                blocks.append((current_title, current_content))
                current_content = []
            current_title = p
        else:
            if current_title is None:
                # create a title on the fly
                current_title = p
            else:
                current_content.append(p)
        i += 1
    if current_title is not None:
        blocks.append((current_title, current_content))
    return blocks

def enhance_resume(input_docx: str, six_points: List[str], output_docx: str) -> None:
    doc = Document(input_docx)
    groups = [six_points[0:2], six_points[2:4], six_points[4:6]]

    projects_heading = _ensure_projects_section(doc)
    project_blocks = _collect_project_blocks(doc, projects_heading)

    # Ensure we have at least 3 project blocks
    while len(project_blocks) < 3:
        # create new project title
        title_p = projects_heading.insert_paragraph_after(f"Project {len(project_blocks)+1}")
        try:
            title_p.style = doc.styles["Heading 3"]
        except Exception:
            pass
        project_blocks.append((title_p, []))

    # Enhance first 3 projects
    for idx in range(3):
        title_p, content_ps = project_blocks[idx]
        # Find insertion point: after last bullet in content or after title
        insertion_p = content_ps[-1] if content_ps else title_p
        # Ensure there is at least one bullet to copy style from; if not, create one and then append
        local_anchor = insertion_p
        # Insert two bullets (Group idx)
        for bullet_text in groups[idx]:
            local_anchor = _insert_bullet_after(doc, local_anchor, bullet_text)

    doc.save(output_docx)
