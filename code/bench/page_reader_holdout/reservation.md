# Visible paragraph holdout 01

The private synthetic file `page-reader-reserve-01.jsonl` is committed by
SHA-256 over its exact UTF-8 bytes, without a BOM, using LF and a final LF.

```text
308603e0ba4fc4167de63ea54943f19f0709ea1bd4aeafccf50a90368199db6a
```

Each of the 60 JSON Lines records has exactly six fields.

| Field | Format |
|---|---|
| id | Integer from 1 through 60, once each |
| group | fact (20), competitor (10), missing (10), report (10) or other (10) |
| title | Synthetic page title |
| lines | Five distinct visible single-line paragraphs, at most 145 characters each |
| speech | One Russian utterance of at most 36 words |
| answer | One-based index of the single sufficient paragraph for fact and competitor, zero for all other groups |
