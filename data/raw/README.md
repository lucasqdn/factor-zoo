# data/raw/

Raw downloaded files, byte-for-byte as fetched from the source (e.g. Ken French Data
Library, WRDS, CRSP/Compustat exports where licensed).

Every file placed here must be accompanied by a provenance note (same basename,
`.provenance.md` suffix, or an entry in a shared `PROVENANCE.md` in this directory)
recording:

- exact source URL or dataset identifier
- date/time fetched
- checksum (sha256) of the file as downloaded
- any manual steps taken to obtain it (e.g. login-gated download)

Do not edit files in this directory by hand. If a source file needs cleaning or
reformatting, do that in `pipeline/` and write the result to `data/processed/`.
