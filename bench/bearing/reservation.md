# Independent Russian holdout for navigation and answer requests

SHA-256 of the exact JSONL bytes, UTF-8 without BOM and LF after every record

    e09b0c983b797cc76580c2e99beb515773807cd7c4a17b8e823eea614b6a774b

The author wrote twelve original scenes independently of the runtime,
training sets and evaluation results. Each scene contains six competing
tab titles and four utterances. Start each utterance with tab zero active.
The target is the zero-based index of one other tab.

| Field | Requested destination | Answer owed |
| --- | --- | --- |
| visit | Target tab | No |
| ask | Target tab | Yes, from that tab |
| local | Stay on tab zero | Yes, from the active page |
| abstain | No navigation | No |

Use the last intended request after corrections. A speaker may quote,
dictate, forbid or withdraw a request without asking the assistant to
carry it out. A change of tab alone cannot settle a content question.
The scenes test intent and destination selection. They do not contain
page bodies for assessing the accuracy of factual answers.
