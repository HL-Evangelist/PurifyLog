# PurifyLog

**A local-first database for recording recombinant protein expression and purification.**

PurifyLog captures structured experimental records from construct through expression and purification to pools and aliquots. It is designed to make successful and unsuccessful outcomes searchable, reproducible, and suitable for later reuse or machine-learning export.

> PurifyLog is a research database. It can generate a frozen, versioned experiment report, but it is not a validated electronic laboratory notebook (ELN). See [Database, reports and ELNs](docs/DATABASE_VS_ELN.md).

## v0.6.1 status

- **Individual:** implemented as a stand-alone local edition.
- **Lab Manager:** implemented as a separate edition with sample and equipment logistics.
- **Organisation:** defined in the shared edition configuration, but not implemented.

The English-language interface and source are provided under the MIT Licence. The researcher manual and some supporting material are currently in Portuguese; see [the documentation index](docs/README.md). The original Portuguese project overview is preserved as [README.pt.md](README.pt.md).

## What it records

- A traceable chain from construct and expression through purification operations, branching pools, aliquots, and tubes.
- Negative results, including no expression, insoluble material, and failed purification.
- EXPERT Supplementary Sheet S2 metadata for bacterial, insect, mammalian, and cell-free expression systems, with validation and spreadsheet import/export.
- People and record provenance, persistent UUIDs, change history, snapshots, and SHA-256 fingerprints for raw instrument files and frozen reports.
- Structured buffer compositions, calculated yield, missing values distinct from measured zero, and data-quality checks.
- FPLC run data from �KTA/UNICORN, Bio-Rad ChromLab, BioLogic, AIA/ANDI `.cdf`, and generic tabular files, with manual entry available.
- Versioned protocols and preparation plans, including recorded deviations.
- JSON, CSV, XLSX, and ML-oriented export with RO-Crate metadata.

The Individual edition runs on the scientist's computer and uses SQLite. Lab Manager adds shared laboratory logistics such as equipment, stock, labels, and sample locations. See [Lab management](docs/LAB_MANAGEMENT.md) for edition-specific details.

## Run from source

PurifyLog requires Python 3.8 or later. The application uses the Python standard library; no package installation is required for the basic source run.

```bash
python launch.py --diagnose
python launch.py
```

On Windows, you can use `START_PURIFYLOG_WINDOWS.bat`. On macOS, use `START_PURIFYLOG_MAC.command`; on Linux, use `sh START_PURIFYLOG_MAC_LINUX.sh`. Keep the terminal window open while the application is running. The application opens in a web browser at a local address.

A new database can be populated with synthetic demonstration records from the application. Do not commit your working `data/` directory or a database containing laboratory records to a public repository.

## Tests

Run the included test suite from the source directory with:

```bash
python -m unittest discover -s tests -v
```

See [VALIDATION.md](VALIDATION.md) for the release's validation notes and platform limitations. Native Windows and macOS behaviour may require testing on those systems; consult that file for the recorded status.

## Documentation

Start with [docs/README.md](docs/README.md), which describes the architecture, data and backups, EXPERT alignment, identifiers and ML export, and the edition-specific guides.

## Licence and citation

PurifyLog is licensed under the [MIT Licence](LICENSE). See [EXPERT_ALIGNMENT.md](docs/EXPERT_ALIGNMENT.md) for the relationship to the EXPERT protein-production metadata recommendations and their publication (DOI: [10.1016/j.jbc.2026.113610](https://doi.org/10.1016/j.jbc.2026.113610)).

