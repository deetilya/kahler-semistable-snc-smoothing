"""Check the finite cochain identities, manuscript, and reproducible source bundles."""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
from hashlib import sha256
import io
from itertools import combinations, permutations, product
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
NAME = "manuscript.tex"
STEM = "kahler-semistable-snc-smoothing-arxiv"
EPOCH = 1798588800
ENV = dict(os.environ, SOURCE_DATE_EPOCH=str(EPOCH))
LOG = ROOT / "code" / "verification_log.txt"
MANIFEST = ROOT / "SHA256SUMS"


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(data):
    return sha256(data).hexdigest()


def faces(word):
    for i in range(len(word)):
        yield (-1) ** i, word[:i] + word[i+1:]


def orientation(word):
    if len(set(word)) < len(word):
        return 0
    return (-1) ** sum(a > b for a, b in combinations(word, 2))


def add(vector, word, scale):
    vector[word] = vector.get(word, 0) + scale
    if not vector[word]:
        del vector[word]


def alternating_add(vector, word, scale):
    add(vector, tuple(sorted(word)), scale * orientation(word))


def cochain_checks():
    # Evaluate identities on tuples, retaining the coefficient of every basis
    # cochain. The empty tuple represents the augmented degree -1.
    count = 0
    for n in range(1, 7):
        vertices = tuple(range(n))
        for size in range(n + 1):
            for w in permutations(vertices, size):
                dd = {}
                for sign, face in faces(w):
                    for sign2, ff in faces(face):
                        alternating_add(dd, ff, sign * sign2)
                check(not dd, "delta squared")
                for vertex in vertices:
                    v = (vertex,)
                    dh, expected = {}, {}
                    for sign, face in faces(w):
                        alternating_add(dh, v + face, sign)
                    for sign, face in faces(v + w):
                        alternating_add(dh, face, sign)
                    alternating_add(expected, w, 1)
                    check(dh == expected, "augmented contraction")
                    count += 1
        # A monomial's zero-exponent pattern determines its simplex.
        for pattern in product((0, 1), repeat=n):
            support = {j for j in vertices if not pattern[j]}
            for k in range(1, n+1):
                for face in combinations(vertices, k):
                    survives = not any(pattern[j] for j in face)
                    check(survives == set(face).issubset(support), "coefficient")
    # Full nerve, including repeated words. Check Alt delta = delta Alt
    # after multiplication by size! to work over the integers.
    words = 0
    for size in range(1, 6):
        for w in product(range(3), repeat=size):
            left, right, extended = {}, {}, {}
            for order in permutations(range(size)):
                permuted = tuple(w[i] for i in order)
                sign = orientation(order)
                for eps, face in faces(permuted):
                    add(left, face, sign * eps)
            for eps, face in faces(w):
                alternating_add(extended, face, eps)
                for order in permutations(range(size-1)):
                    key = tuple(face[i] for i in order)
                    add(right, key, size * eps * orientation(order))
            check(left == right, "alternation and faces")
            if len(set(w)) != size:
                check(not extended, "extension by zero")
            words += 1
    return count, words


def source_checks(data):
    source = data.decode("ascii")
    check(b"\r" not in data and b"\0" not in data, "source encoding")
    keys = re.findall(r"\\bibitem\{([^{}]+)\}", source)
    labels = re.findall(r"\\label\{([^{}]+)\}", source)
    cites = {k.strip() for group in re.findall(
        r"\\cite(?:\[[^]]*\])?\{([^{}]+)\}", source) for k in group.split(",")}
    refs = set(re.findall(r"\\(?:eq)?ref\{([^{}]+)\}", source))
    for defined, used, name in [(keys, cites, "citations"), (labels, refs, "labels")]:
        check(len(defined) == len(set(defined)), "duplicate " + name)
        check(set(defined) == used, name + " difference " + str(set(defined) ^ used))
    check(not re.search(r"\\(?:input|include|bibliography|includegraphics)\b", source),
          "external dependency")
    check(all(x in source for x in (r"\ifXeTeX", r"\pdfoutput=1", "{booktabs}",
          "{hyperref}", "Raditya Muhyidin Wijaya", "Independent Researcher",
          "0009-0000-7625-6596", "30 December 2026", "OpenAI Codex",
          "Google Antigravity", "no Lean 4", "Disclosure of AI Assistance")),
          "required source fields")
    return len(keys), len(labels)


def archive_bytes(ext, data):
    out = io.BytesIO()
    if ext == "tar.gz":
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=EPOCH,
                           compresslevel=9) as gz:
            with tarfile.open(mode="w", fileobj=gz, format=tarfile.USTAR_FORMAT) as tar:
                info = tarfile.TarInfo(NAME)
                info.size, info.mode, info.mtime = len(data), 0o644, EPOCH
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                tar.addfile(info, io.BytesIO(data))
    else:
        date = dt.datetime.fromtimestamp(EPOCH, dt.timezone.utc).timetuple()[:6]
        info = zipfile.ZipInfo(NAME, date_time=date)
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        with zipfile.ZipFile(out, mode="w") as z:
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return out.getvalue()


def unpack(archive, target):
    if archive.suffix == ".gz":
        with tarfile.open(archive, mode="r:gz") as f:
            check(f.getnames() == [NAME], "unexpected tar content")
            member = f.getmember(NAME)
            check(member.isfile(), "unexpected tar member type")
            data = f.extractfile(member).read()
    else:
        with zipfile.ZipFile(archive) as f:
            check(f.namelist() == [NAME] and f.testzip() is None, "unexpected ZIP content")
            check(f.getinfo(NAME).external_attr >> 16 == 0o100644, "ZIP member type")
            data = f.read(NAME)
    (target / NAME).write_bytes(data)
    return data


def run(args, directory):
    result = subprocess.run(args, cwd=directory, env=ENV, capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    text = result.stdout + result.stderr
    check(result.returncode == 0, text[-2500:])
    return text


def log_checks(data):
    text = data.decode("utf-8", errors="replace")
    bad = re.findall(r"(?im)^.*(?:warning:|overfull|underfull|undefined|"
                     r"missing character:|rerun to|^!|latex error:).*$", text)
    check(not bad, str(bad))
    pages = re.search(r"Output written on manuscript\.(?:xdv|pdf) \((\d+) pages?", text)
    check(pages, "page count missing")
    return int(pages[1])


def compile_tex(directory, engine="tectonic"):
    if engine == "tectonic":
        out = run([engine, "--keep-logs", "-Z", "deterministic-mode", NAME], directory)
        check(not re.search(r"(?im)^(?:warning:|error:|fontconfig error:)", out), out)
    else:
        for _ in range(3):
            run([engine, "-interaction=nonstopmode", "-halt-on-error",
                 "-no-shell-escape", NAME], directory)
    log = (directory / "manuscript.log").read_bytes()
    return (directory / "manuscript.pdf").read_bytes(), log_checks(log), log


def pdf_checks(data, pages):
    import pymupdf
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        check(len(doc) == pages, "PDF length")
        check(doc.metadata["author"] == "Raditya Muhyidin Wijaya", "author metadata")
        check(not doc.embfile_count(), "attachments")
        text = "\n".join(page.get_text() for page in doc)
        check("??" not in text and "\ufffd" not in text, "PDF text")
        for i, page in enumerate(doc, 1):
            check(page.get_text().strip().endswith(str(i)), "page number")
            for box in page.get_text("blocks"):
                check(min(box[0:2]) > 5 and box[2] < page.rect.width-5
                      and box[3] < page.rect.height-5, "content near page boundary")
            for link in page.get_links():
                check(("uri" in link and link["uri"].startswith("https://"))
                      or 0 <= link.get("page", -1) < pages, "link destination")
        return text + str(doc.metadata)


def file_list(build):
    return sorted((p for p in ROOT.rglob("*") if p.is_file() and p != MANIFEST
                  and not (build and p.relative_to(ROOT).parts[0] == "tmp")),
                  key=lambda p: p.relative_to(ROOT).as_posix())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true",
                        help="regenerate PDF, log, source bundles, verification record and hashes")
    parser.add_argument("--pdflatex", action="store_true", help="also test pdfLaTeX in isolation")
    args = parser.parse_args()
    notes = []
    check(shutil.which("tectonic"), "tectonic must be on PATH")
    n, w = cochain_checks()
    notes.append(f"PASS simplex contraction and differential through 6 vertices ({n} contractions)")
    notes.append(f"PASS repeated-word signs and alternating projection ({w} words)")
    data = (PAPER / NAME).read_bytes()
    keys, labels = source_checks(data)
    notes.append("PASS all binary zero-exponent patterns through 6 local branches")
    notes.append(f"PASS ASCII (0 non-ASCII bytes), {keys} cited entries, {labels} used labels")
    notes.append(f"Source SHA-256 {digest(data)}")
    notes.append(run(["tectonic", "--version"], ROOT).strip() + f" | SOURCE_DATE_EPOCH={EPOCH}")
    with tempfile.TemporaryDirectory(prefix=".check-", dir=ROOT) as temp:
        work = Path(temp)
        cfg = work / "fonts.conf"
        cfg.write_bytes(b'<?xml version="1.0"?><fontconfig></fontconfig>\n')
        ENV["FONTCONFIG_FILE"] = str(cfg)
        clean = work / "source"
        clean.mkdir()
        (clean / NAME).write_bytes(data)
        pdf, pages, log = compile_tex(clean)
        if args.build:
            (PAPER / "manuscript.pdf").write_bytes(pdf)
            (PAPER / "manuscript.log").write_bytes(log)
        check(pdf == (PAPER / "manuscript.pdf").read_bytes(), "reference PDF mismatch")
        check(log_checks((PAPER / "manuscript.log").read_bytes()) == pages, "reference log")
        extracted = pdf_checks(pdf, pages)
        notes.append(f"PASS {pages} pages, PDF metadata, text, links, bounds and clean TeX log")
        notes.append(f"PDF SHA-256 {digest(pdf)}")
        for ext in ["tar.gz", "zip"]:
            archive = ROOT / "arxiv" / (STEM + "." + ext)
            raw = archive_bytes(ext, data)
            if args.build:
                archive.write_bytes(raw)
            check(raw == archive.read_bytes(), "archive bytes differ (check zlib version)")
            dest = work / ext
            dest.mkdir()
            check(unpack(archive, dest) == data, "extracted source mismatch")
            rebuilt, count, _ = compile_tex(dest)
            check(rebuilt == pdf and count == pages, "rebuild mismatch")
            notes.append(f"PASS {ext} single root source, fixed bytes, fresh extraction, identical PDF")
            notes.append(f"{ext} SHA-256 {digest(raw)}")
        if args.pdflatex:
            dest = work / "pdftex"
            dest.mkdir()
            (dest / NAME).write_bytes(data)
            other, count, _ = compile_tex(dest, "pdflatex")
            pdf_checks(other, count)
            notes.append(run(["pdflatex", "--version"], work).splitlines()[0])
            notes.append(f"PASS pdfLaTeX compatibility, three passes, {count} pages, clean final log")
    check(not re.search(r"(?i)[a-z]:[\\/](users|documents)|\b(?:internal only|to do|fixme)\b",
                        extracted + data.decode("ascii")), "private path or unfinished text")
    notes.append("Finite and build checks only. No formal verification of the proof.")
    report = ("\n".join(notes) + "\n").encode("utf-8")
    if args.build:
        LOG.write_bytes(report)
    files = file_list(args.build)
    check(len(files) == 9, "expected exactly nine files besides SHA256SUMS")
    manifest = "".join(f"{digest(p.read_bytes())}  {p.relative_to(ROOT).as_posix()}\n"
                       for p in files).encode("utf-8")
    if args.build:
        MANIFEST.write_bytes(manifest)
    check(MANIFEST.read_bytes() == manifest, "SHA256SUMS or inventory mismatch")
    print(report.decode("utf-8"), end="")
    print(f"PASS manifest covers {len(files)} files")


if __name__ == "__main__":
    main()
