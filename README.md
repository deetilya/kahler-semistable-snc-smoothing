# Line bundles on isotrivial smoothings of projective normal crossing varieties

**Preprint Release (v1.0) · 30 December 2026**  
Raditya Muhyidin Wijaya · Independent Researcher · [ORCID 0009-0000-7625-6596](https://orcid.org/0009-0000-7625-6596)

[Read the 12-page manuscript](paper/manuscript.pdf) · [TeX source](paper/manuscript.tex) · [Literature and scope record](STAGE_B_LITERATURE_BASELINE.md)

## Result and scope

The paper addresses the single-manifold reading of [MathOverflow 497162](https://mathoverflow.net/questions/497162). One projective embedding of the **entire** reduced normal crossing fiber is assumed. Different local branches may belong to the same irreducible component. The smooth fibers over a small punctured disc are all biholomorphic to one complex manifold.

Under these hypotheses every holomorphic line bundle on the central fiber extends to a common smaller neighborhood. An extension of the polarization has positive vertical curvature there. The common smooth fiber is therefore projective and Kähler. Section 6 explains why an arbitrary varying family is a different problem and computes an example in which a polarization fails to extend.

The source review found no exact previous solution in the records inspected. The evidence and access limits are documented separately. There is no priority claim, external peer-review claim or Lean 4 formalization. The mathematical argument requires human review.

## Package

| File | Purpose |
|---|---|
| [Manuscript](paper/manuscript.pdf), [source](paper/manuscript.tex), [final TeX log](paper/manuscript.log) | Self-contained source with inline bibliography and its reference build |
| [Literature record](STAGE_B_LITERATURE_BASELINE.md) | Primary sources, hypothesis comparisons, status evidence and limits |
| [Checker](code/verify.py) and [verification record](code/verification_log.txt) | Finite sign checks, packaging and build checks |
| [Tar archive](arxiv/kahler-semistable-snc-smoothing-arxiv.tar.gz) and [ZIP archive](arxiv/kahler-semistable-snc-smoothing-arxiv.zip) | Each contains only `manuscript.tex` at its root |
| [Checksums](SHA256SUMS) | SHA-256 of every other file in this package |

## Reproduction

The reference run used Python 3.14.8, PyMuPDF 1.28.2, zlib-ng reporting 1.3.1.zlib-ng, Tectonic 0.17.0 with its cached bundle and pdfTeX 1.40.29 from TeX Live 2026. The checker uses Python's standard library and PyMuPDF. Put Tectonic on the executable search path. Exact archive compression and PDF bytes can depend on the compressor and typesetting bundle.

From the package root, run the following to verify the existing files without replacing them.

```text
python code/verify.py
```

With pdfLaTeX available, add `--pdflatex` for a separate three-pass build with shell escape disabled. To regenerate the reference PDF, TeX log, both archives, verification record and checksum list from the source, use `python code/verify.py --build --pdflatex`. Only use the regeneration mode when those replacements are intended. The reference command in the paper directory is

```powershell
$env:SOURCE_DATE_EPOCH='1798588800'
tectonic --keep-logs -Z deterministic-mode manuscript.tex
```

The checker supplies a temporary minimal Fontconfig file so the bundled fonts can be used without a system configuration. It builds the loose source and each newly extracted archive in separate temporary directories. It checks the complete PDF bytes against the reference, validates the final logs and PDF destinations, and independently recreates the archive bytes. The pdfLaTeX compatibility check examines the final log and PDF independently. Cross-engine byte identity is not expected.

The finite tests enumerate simplex contractions through six vertices, all corresponding zero-exponent patterns, and words of lengths one through five on three letters, including repeated entries. They exercise the cochain signs in Section 2. They do not establish the analytic theorems or the proof as a whole.
