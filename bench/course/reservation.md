# Course · held motion requests

SHA-256 of the UTF-8 JSONL file with LF endings and no BOM

`1e4e2a1e63c890398ca3a1a3cb29c1f4a59933911e01a3060fbc1ab125d288e7`

The 48 independent Russian requests use consecutive keys starting at 1.
The boundary marker in a compound request separates a complete first
request from its continuation. The corrections use the same marker
before the replacement or withdrawal. The remaining controls have none.

| Group | Cases | Scope |
|---|---:|---|
| right, left | 3 each | One neighboring tab in the stated direction |
| first, last | 3 each | The tab at the named end of the strip |
| down, up | 3 each | A small vertical move in the document |
| top, bottom | 3 each | The corresponding document endpoint |
| other | 8 | Another real operation |
| deny | 8 | Quotation, refusal, uncertainty or conditional speech |
| repair | 8 | One original request per motion type, then a correction or cancellation |
