GEOMETOR • haeckel
==================

**Visit the Online Archive:** https://geometor.github.io/haeckel/

**Exact symbolic promorphology, polyhedral radiolaria, and complete archival Book Codex of Ernst Haeckel's** *Kunstformen der Natur* **(1899–1904)**

Mission
-------

``geometor/haeckel`` anchors Ernst Haeckel (1834–1919) in the `GEOMETOR Digital Library <https://geometor.com>`_'s **Morphogenesis & Natura** lineage—bridging classical Platonic stereometry (Euclid Book XIII, Pacioli, Kepler) with D'Arcy Wentworth Thompson's *On Growth and Form* (1917) and Alan Turing's reaction-diffusion spherical harmonics (1952–1954).

Editions & Symbolic Engine
--------------------------

- `Art Forms in Nature (Kunstformen der Natur, 1899–1904) <https://geometor.github.io/haeckel/kunstformen_der_natur/>`_:
  - **109 canonical Book Codex units**: 1899 *Vorwort* (Preface), **all 100 Adolf Giltsch plates** across 10 Decades (*Lieferungen* 1–10) in true un-inverted color (``invert_png: false``), and all 8 sections of the 51-page 1904 *Supplement-Heft* (including all four systematic and promorphological tables, crowned by *Zweite Tabelle*, p. 49).
  - **423 archival BHL / Smithsonian folio scans** (``KunstformenderN00Haec``), inspected page-by-page via multimodal scan vision and deterministically compiled from ``resources/kunstformen_der_natur/``.
- **Exact Symbolic Geometry (`src/geometor/haeckel/`)**:
  - ``radiolaria.py``: Exact ``SymPy`` / ``geometor.polyhedra`` hollow ``Solid3D`` skeletons for *Circogonia icosahedra* (:math:`I_h`, :math:`\mathbb{Q}(\phi)`, spread :math:`4/9`), *Circorrhegma dodecahedra* (:math:`I_h`, spread :math:`4/5`), *Circoporus octahedrus* (:math:`O_h`, spread :math:`8/9`), *Callimitra carolotae* (:math:`T_d`, Maraldi–Plateau spread :math:`8/9`), and *Hexacontium* (:math:`O_h`), plus symbolic proofs of the **Euler–Goldberg spherical obstruction** (*Aulonia hexagona*) and **3D crystallographic restriction theorem**.
  - ``promorphology.py``: Exact symbolic :math:`3 \times 3` orthogonal matrix generators verifying all 10 Haeckelian Promorphology symmetry classes against Schoenflies point groups (:math:`C_1, C_s, C_{4v}, C_{5v}, C_{8v}, D_{2h}, D_{6h}, T_d, O_h, I_h`).
  - ``figures.py`` & ``assemble.py``: Calibrated 3D ``.euclid-graphic`` companion SVGs and deterministic ``publish assemble`` codex compiler.

Local Build & Verification
--------------------------

.. code-block:: bash

   uv run --no-sync pytest
   ruff check src tests demos
   publish build

Part of the GEOMETOR Digital Library
------------------------------------

Explore all **Digital Editions** and **Catalogs** at https://geometor.com/books/.
