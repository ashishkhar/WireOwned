# Paired document protocol

Freeze experiment.py and this protocol before generation. Use its 20 synthetic descriptors once each, with ten topics crossed with ASCII and non-ASCII labels. Balance five arbitrary byte budgets spanning short notices (64, 96, 128, 160, 224) across both groups. Group by input, regardless of the answer. The ten topic pairs share instructions, with different fictional names. No estimates of real document frequencies are intended.

Shuffle the 40 calls with seed 788. Use the pinned model and decoding parameters in experiment.py. Retain every completion including empty or token-limited answers. No retry, normalization, stripping, or manual edits. Compare one whole-document read per descriptor under three policies.

1. Advertise the target, request exactly that many UTF-8 bytes, and return the entire completion unchanged.
2. Reuse that same completion and target, returning the service function _fit(text, 0, target, target).
3. Withhold size until open. Omit only the byte instruction, generate once, and advertise and return the resulting UTF-8 bytes.

Count short, exact and long reads against each policy's own advertised length, strict UTF-8 failures, exact byte equality with that policy's original completion, and retention of the whole original as a prefix (allows padding). Record each cut and addition in bytes, totals and sorted positive distributions by direction. Summarize overall and by descriptor group. Byte preservation says nothing about semantic quality. The open policy has agreement by construction.

Count calls analytically for 20 distinct listed files with cached generation, no retries, and first reads of 0, 5, 10, 15 or 20 files. Distinguish eager content generation for all listings, fixed metadata with generation on first read, and generation at first open. Report both when every open leads to a read and when every file is opened. Fixed metadata costs zero model calls. No clients, network activity, timing, engagement or deployment inference.
