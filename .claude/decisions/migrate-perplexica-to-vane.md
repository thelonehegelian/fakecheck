# Migrate research provider from Perplexica to Vane
- **Change:** Rename the Perplexica integration to Vane (client, settings, exceptions, Docker, docs) and send Vane's required `sources` list instead of the removed `focusMode`.
- **Load-bearing assumption:** Vane's `/api/providers` and non-streaming `/api/search` keep the shapes in `docs/API/SEARCH.md` (v1.12.2): `message` plus `sources[].metadata.url`.
- **Rejected:** Clean break that drops `PERPLEXICA_*` env vars — would break the Railway deployment until its variables are renamed; `AliasChoices` keeps both names working at no real cost.
- **Unverified risk:** Not tested against a live Vane instance (needs provider API keys). `/v1/health` now reports the research provider under `vane` instead of `perplexica`; any external monitor that reads that key must change. Old Perplexica settings in `config.toml` are not migrated — providers must be re-added in Vane's setup screen.
- **Shape-changing?** No — same research-provider boundary and fallback flow; only the provider's name and request payload change. (No ARCHITECTURE.md exists.)
