# AuditForge v5.0 — Dataset Studio

## Quick start

1. Back up the previous installation, stop its server, and extract the upgrade ZIP directly into the existing project directory. Do not delete `.env`, `data/`, `private/` or the virtual environment.
2. Start the normal backend with `python -m uvicorn app:app --host 127.0.0.1 --port 8000` (use `.\.venv\Scripts\python.exe` on Windows), or start the independent judge demo with `python mobile_judge.py` (port 8002).
3. Sign in. Choose **Upload a company ZIP · Dataset studio**, or open `/dataset` on the same origin. Choose a standard ZIP and assessment date, then click **Upload & analyze**.
4. Review Findings, Sources, Deadlines, Record mappings, Investigations, Remediation and ISO topics. Source buttons open extracted records. Download original files from the locally selected ZIP. Export an assessment JSON or a case PDF before leaving the studio.
5. For another company, clear the dataset and select another ZIP. The original installed workspace and its approval history are never overwritten.

## Vercel

Deploy the merged release using the existing FastAPI project and `pyproject.toml`. Keep `AUDITFORGE_VERCEL_SECRET` as a stable random secret (at least 32 characters). Set `AUDITFORGE_PUBLIC_URL` to the exact HTTPS origin if necessary. The existing public judge workspace remains read-only. Dataset Studio is an independent temporary analysis space, not the shared judge database.

### Spur AI

Either enter a personal Spur API key and model directly in Dataset Studio, or use an authorized server key. For Vercel, configure these **server-only** environment variables (do not prefix them with NEXT_PUBLIC or commit them):

- `AUDITFORGE_DATASET_AI_CODE`: random private access code, at least 16 characters. Generate with `python -c "import secrets; print(secrets.token_urlsafe(24))"`.
- `AUDITFORGE_DATASET_SPUR_KEY`: text API key.
- `AUDITFORGE_DATASET_SPUR_MODEL`: e.g. `spur-chat-large` (must match the key's model access).
- `AUDITFORGE_DATASET_VISION_KEY`: separate vision API key.
- `AUDITFORGE_DATASET_VISION_MODEL`: e.g. `spur-vision`.

Redeploy after changing variables. Leave personal key inputs empty and enter the private access code in Dataset Studio. Do not publish the access code or credentials. For local private admin use, the existing `.env` `AUDITFORGE_ALLOW_AI=1`, `SPUR_API_KEY`, `SPUR_MODEL`, `SPUR_VISION_API_KEY`, `SPUR_VISION_MODEL` settings also work. The ordinary synthetic demo intentionally does not use owner credits. For public demo visitors, own-key AI is available in Dataset Studio. Shared credit access is not publicly enabled by default; there is no durable cross-instance rate limiter.

Select external processing consent before using AI. Use **Ask Spur** for source-grounded questions. In Sources, open an unfamiliar document and select **Extract candidate facts with Spur**. Check the quoted evidence, select only correct mappings, enter the applicable scope and explicitly include them. These remain unverified assertions. For a scanned PDF or image, select a page and **Transcribe selected page** with the vision key/model. Compare the transcription against the original. The model may err; a matched quote does not establish meaning, scope or conformity. No automatic AI bulk processing or automatic approvals.

## Architecture and limits

The browser reads the ZIP directory, validates paths, checks CRC and decompresses standard stored/deflated files. It sends bounded batches to FastAPI; each batch is parsed using the existing document ingestion engine. The backend returns compressed HMAC-signed evidence packets bound to the current authenticated session. Analysis combines them across requests, so Vercel cold starts do not require retaining uploaded company data on a local disk. The browser keeps packets in memory, not localStorage, and keys are not included in exports. Temporary parsing files are removed after each request. Hosting infrastructure can still process request data; do not upload restricted material without authorization.

Maximums: standard ZIP up to 100 MB compressed, 150 MB expanded, 1,000 entries, individual files up to 2.6 MB, batches up to 2.6 MB raw/24 files, at most 300 batches, and combined encoded evidence packets up to 3.5 MB / 30 MB decoded. Larger individual files, unsafe paths, encrypted/ZIP64 archives, malformed or oversized Office files, unsupported compression and unsupported formats are rejected, skipped or reported. The original parser excludes challenge guidance and restricted HR names. Very large extracted responses are refused, not silently presented as complete. Standard Vercel payload limit is 4.5 MB; batching keeps requests below that limit. This release does not require persistent cloud storage, but is not a persistent multi-company quality management database. Refresh, sign-out, role switching or session expiry requires re-upload. Existing private workspace continues to support its persistent local workflows.

CSV/XLSX with recognized headers, native schemas and portable schemas receive deterministic checks. PDF/Word/email/text files are indexed and searchable; arbitrary content can be analyzed with Spur and explicitly mapped. Unknown formats remain unsupported or searchable only. Scans require selected-page vision processing. Long extracted blocks can be truncated. Dates must use supported ISO-style formats; ambiguous columns and effective dates are not guessed. No guarantee of finding all nonconformities, interpreting arbitrary data, or obtaining ISO certification. A production system would additionally require persistent tenant-isolated storage, individual accounts, access control audit, retention policies, and rate limits.
