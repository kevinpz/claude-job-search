#!/usr/bin/env python3
"""Render cv_base.md to PDF using fpdf2."""

import re
import sys
from pathlib import Path
from fpdf import FPDF

# Colors
ACCENT = (13, 127, 165)  # #0d7fa5
BLACK = (26, 26, 26)
GRAY = (100, 100, 100)

FONT_DIR = "/System/Library/Fonts/Supplemental"


class CVRenderer(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=12)
        self.add_font("Arial", "", f"{FONT_DIR}/Arial.ttf")
        self.add_font("Arial", "B", f"{FONT_DIR}/Arial Bold.ttf")
        self.add_font("Arial", "I", f"{FONT_DIR}/Arial Italic.ttf")
        self.add_font("Arial", "BI", f"{FONT_DIR}/Arial Bold Italic.ttf")

    def header(self):
        pass

    def footer(self):
        pass

    def add_heading1(self, text):
        self.set_font("Arial", "B", 18)
        self.set_text_color(*ACCENT)
        self.cell(w=0, h=8, text=text, new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(0.5)

    def add_contact_line(self, text):
        self.set_font("Arial", "", 8.5)
        self.set_text_color(*GRAY)
        h = 5
        # Split on bullet, " • ", or " | "
        if "\u2022" in text:
            parts = [p.strip() for p in text.split("\u2022") if p.strip()]
        elif " • " in text:
            parts = [p.strip() for p in text.split(" • ") if p.strip()]
        elif " | " in text:
            parts = [p.strip() for p in text.split(" | ") if p.strip()]
        else:
            parts = [text.strip()]
        # Build segments with links
        segments = []
        for p in parts:
            if "linkedin.com/in/" in p or p.startswith("in/"):
                handle = p.split("in/")[-1].strip()
                segments.append((p, f"https://www.linkedin.com/in/{handle}"))
            elif "@" in p:
                segments.append((p, f"mailto:{p}"))
            else:
                segments.append((p, None))
        sep = "  |  "
        sep_w = self.get_string_width(sep)
        total_w = sum(self.get_string_width(s[0]) for s in segments) + sep_w * (len(segments) - 1)
        self.set_x((self.w - total_w) / 2)
        for j, (label, url) in enumerate(segments):
            w = self.get_string_width(label) + 1
            if url:
                self.set_text_color(*ACCENT)
                self.cell(w=w, h=h, text=label, link=url)
                self.set_text_color(*GRAY)
            else:
                self.cell(w=w, h=h, text=label)
            if j < len(segments) - 1:
                self.cell(w=sep_w, h=h, text=sep)
        self.ln(h)

    def add_heading2(self, text):
        self.ln(4)
        self.set_font("Arial", "B", 11)
        self.set_text_color(*ACCENT)
        self.cell(w=0, h=6, text=text, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*ACCENT)
        self.set_line_width(0.4)
        y = self.get_y()
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.ln(1.5)

    def add_heading3(self, text):
        self.ln(5)
        # Avoid orphaned headings: if less than 30mm left on page, start a new one
        if self.get_y() > (self.h - self.b_margin - 30):
            self.add_page()
        self.set_font("Arial", "B", 9.5)
        self.set_text_color(*BLACK)
        parts = [p.strip() for p in text.split("|")]
        if len(parts) == 3:
            title, company, years = parts
            left = f"{title}  |  {company}"
            self.cell(w=0, h=5, text=left, new_x="LMARGIN")
            self.set_font("Arial", "", 9)
            self.set_text_color(*GRAY)
            self.cell(w=0, h=5, text=years, new_x="LMARGIN", new_y="NEXT", align="R")
        else:
            self.cell(w=0, h=5, text=text, new_x="LMARGIN", new_y="NEXT")

    def add_location(self, text):
        self.set_font("Arial", "I", 8.5)
        self.set_text_color(*GRAY)
        self.cell(w=0, h=4.5, text=text, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def add_bullet(self, text):
        self.set_font("Arial", "", 9.5)
        self.set_text_color(*BLACK)
        bullet_w = 4
        self.cell(w=bullet_w, h=4.5, text="\u2022")
        self.multi_cell(w=self.w - self.l_margin - self.r_margin - bullet_w, h=4.5, text=text, new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

    def add_centered_line(self, text):
        """Centered gray line for header block (location, bilingual, etc.)."""
        self.set_font("Arial", "", 8.5)
        self.set_text_color(*GRAY)
        self.cell(w=0, h=5, text=text, new_x="LMARGIN", new_y="NEXT", align="C")

    def add_cert_line(self, text):
        self.set_font("Arial", "", 9.5)
        self.set_text_color(*BLACK)
        bullet_w = 4
        self.cell(w=bullet_w, h=5, text="\u2022")
        if "**" in text:
            # Temporarily shift left margin so write() wraps align with text, not bullet
            orig_lmargin = self.l_margin
            self.set_left_margin(self.l_margin + bullet_w)
            parts = text.split("**")
            for i, part in enumerate(parts):
                if not part:
                    continue
                is_bold = (i % 2 == 1)
                self.set_font("Arial", "B" if is_bold else "", 9.5)
                self.write(h=5, text=part)
            self.ln(5)
            self.set_left_margin(orig_lmargin)
        else:
            self.set_font("Arial", "", 9.5)
            self.multi_cell(w=self.w - self.l_margin - self.r_margin - bullet_w, h=5, text=text, new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

    def add_paragraph(self, text):
        """Regular paragraph text, handles **bold** with wrapping."""
        self.set_text_color(*BLACK)
        if "**" not in text:
            self.set_font("Arial", "", 9.5)
            self.multi_cell(w=0, h=5, text=text, new_x="LMARGIN", new_y="NEXT")
            self.ln(2)
            return
        # Pattern: "**Label:** rest of text" — print bold label inline, then multi_cell the rest
        parts = text.split("**")
        # Print each segment; for the last plain segment use multi_cell to wrap
        for i, part in enumerate(parts):
            if not part:
                continue
            is_bold = (i % 2 == 1)
            self.set_font("Arial", "B" if is_bold else "", 9.5)
            # If this is the last segment and it's long, use multi_cell
            is_last = (i == len(parts) - 1)
            if is_last and not is_bold:
                self.multi_cell(w=0, h=5, text=part, new_x="LMARGIN", new_y="NEXT")
            else:
                pw = self.get_string_width(part)
                self.cell(w=pw, h=5, text=part, new_x="END")
        self.ln(2)


def render(input_md="input/cv_base.md", output_pdf=None):
    md_path = Path(input_md)
    lines = md_path.read_text().strip().split("\n")

    if output_pdf is None:
        output_pdf = Path("output") / "cv_kevin_printz.pdf"
    else:
        output_pdf = Path(output_pdf)
    output_pdf.parent.mkdir(exist_ok=True)

    pdf = CVRenderer()
    pdf.add_page()
    pdf.set_margins(16, 13, 16)
    pdf.set_x(16)

    in_header = True
    i = 0
    while i < len(lines):
        line = lines[i].strip()

        if not line or line == "---":
            i += 1
            continue

        if line.startswith("# ") and not line.startswith("## "):
            pdf.add_heading1(line[2:])
        elif line.startswith("## "):
            in_header = False
            pdf.add_heading2(line[3:])
        elif line.startswith("### "):
            pdf.add_heading3(line[4:])
        elif line.startswith("*") and line.endswith("*") and not line.startswith("**"):
            pdf.add_location(line.strip("*"))
        elif line.startswith("- **") or (line.startswith("- ") and "**" in line):
            pdf.add_cert_line(line[2:])
        elif line.startswith("- "):
            pdf.add_bullet(line[2:])
        elif "@" in line and "in/" in line:
            pdf.add_contact_line(line)
        elif in_header:
            pdf.add_centered_line(line)
        else:
            pdf.add_paragraph(line)

        i += 1

    pdf.output(str(output_pdf))

    data = output_pdf.read_bytes()
    page_count = len(re.findall(b"/Type /Page[^s]", data))
    print(f"PDF saved to {output_pdf} ({page_count} pages)")
    return output_pdf


if __name__ == "__main__":
    md = sys.argv[1] if len(sys.argv) > 1 else "cv_base.md"
    out = sys.argv[2] if len(sys.argv) > 2 else None
    render(md, out)
