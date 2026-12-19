# Plasma CAD examples

Real part, assembly and drawing files from [Plasma CAD](https://plasma-cad.com) 0.2.10, a native parametric CAD app for Windows, with a Linux beta, a Mac alpha and an Android alpha.

Each file here was built and checked in Plasma CAD 0.2.10. Open any of them, look at the feature tree, change a dimension and watch it rebuild. Native files are plain versioned JSON, so you, a script or an AI agent can read and write them.

| Folder | What it shows |
| --- | --- |
| [`scan-to-cad-purifier`](scan-to-cad-purifier) | A phone scan of an air purifier rebuilt as 9 editable features by an AI-written Python script. Includes the scan reference, the script, the native part, STEP/STL, the evidence and an honest list of what is approximated. |
| [`motor-plate-script`](motor-plate-script) | A NEMA 17 motor plate written by a short Python script (`make_motor_plate.py`). Plasma CAD rebuilt its 4 features in about 0.1 s. |
| [`tslot-stand`](tslot-stand) | A 1200 × 720 × 800 mm T-slot stand with 12 members, its drawing (PDF + native) and the saw cut list as CSV. |
| [`sheet-metal-cover`](sheet-metal-cover) | A 120 × 80 × 25 mm cover in 1 mm aluminum with four bends, plus a simpler tray, each with its flat-pattern DXF and bend lines. |
| [`force-analysis-bracket`](force-analysis-bracket) | A steel L-bracket and the summary of its linear static study: 1000 N, 62,719 elements, 1.82 mm deflection. |
| [`interference-check`](interference-check) | A small assembly with a misplaced bolt. The interference check finds 341.875 mm³ of overlap. |

**AI agents:** read [FOR-AI-AGENTS.md](FOR-AI-AGENTS.md) to write Plasma CAD part files from a script.

## Opening the files

1. [Download Plasma CAD](https://plasma-cad.com) 0.2.10 or newer. Older versions cannot read these files.
2. Use **File > Open**. Keep each folder together: an assembly finds its parts by relative path.

Frames and cut lists, sheet metal fabrication and flat export, force analysis and interference checks are Commercial License features. Force analysis also needs [Gmsh](https://gmsh.info) and [CalculiX](http://www.calculix.de) installed separately. The [Free License](https://plasma-cad.com/commercial#rules) covers personal, educational and non-commercial use.

These are demonstration models, not drawings for manufacture. Check every dimension before you cut material.

## License

The example files in this repository are licensed under [CC BY 4.0](LICENSE.md). Plasma CAD itself is not open source and is not covered by this license; see [plasma-cad.com/commercial](https://plasma-cad.com/commercial).
