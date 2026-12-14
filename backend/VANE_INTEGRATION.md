# Vane Integration Guide

## Overview

FakeCheck now uses **[Vane](https://github.com/ItzCrazyKns/Vane)** (formerly Perplexica) as the primary research provider, with automatic fallback to Perplexity Sonar. Vane is an open-source AI-powered search engine that runs on your local machine.

## ✨ Benefits

- **No API costs** - Vane is self-hosted and free
- **Privacy-focused** - All searches run on your own hardware
- **Multiple search engines** - Combines results from various sources
- **Automatic fallback** - Seamlessly switches to Perplexity Sonar if Vane is unavailable
- **Flexible configuration** - Easy to enable/disable via environment variables

## 🚀 Quick Start

### 1. Install Vane

Follow the [official Vane installation guide](https://github.com/ItzCrazyKns/Vane):

```bash
# Using Docker (recommended)
docker run -d -p 3000:3000 \
  -v vane-data:/home/vane/data \
  --name vane \
  itzcrazykns1337/vane:latest
```

Then open http://localhost:3000 and add your model providers (API keys, models) in the setup screen.
Vane saves these settings in `/home/vane/data/config.json`, inside the `vane-data` volume.
Vane does not use a `config.toml` file any more.

### 2. Configure FakeCheck

Add these environment variables to your `.env` file:

```bash
# Enable Vane
VANE_ENABLED=true
VANE_ENDPOINT=http://localhost:3000

# Configure search behavior
VANE_SOURCES=web
VANE_OPTIMIZATION_MODE=balanced

# Enable fallback to Perplexity Sonar
RESEARCH_FALLBACK_ENABLED=true
PERPLEXITY_API_KEY=your_perplexity_api_key  # Only needed if fallback enabled
```

### 3. Verify Integration

Check the health endpoint:

```bash
curl http://localhost:8000/v1/health | python3 -m json.tool
```

You should see:
```json
{
  "status": "healthy",
  "services": {
    "vane": "healthy",
    "sonar": "healthy",
    "groq": "healthy"
  }
}
```

## 🔧 Configuration Options

### Sources

Vane replaced Perplexica's single "focus mode" with a list of sources. Set one or more, comma-separated:

- `web` (default) - General web search
- `academic` - Academic papers and scholarly sources
- `discussions` - Forums and discussions (Reddit and similar)

```bash
VANE_SOURCES=web,academic
```

An old `PERPLEXICA_FOCUS_MODE` value still works and maps to a source:
`webSearch` → `web`, `academicSearch` → `academic`, `redditSearch` → `discussions`.
`writingAssistant`, `wolframAlphaSearch` and `youtubeSearch` no longer exist in Vane and map to `web`.

### Optimization Modes

Balance between speed and quality:

- `balanced` (default) - Good balance of speed and quality
- `speed` - Faster results with slightly lower quality
- `quality` - Best answers, slowest

```bash
VANE_OPTIMIZATION_MODE=speed
```

### Old variable names

Vane was called Perplexica before. The backend still reads the old `PERPLEXICA_*` variables,
so an existing deployment keeps working. When both names are set, the `VANE_*` value wins.

| New | Old |
|-----|-----|
| `VANE_ENABLED` | `PERPLEXICA_ENABLED` |
| `VANE_ENDPOINT` | `PERPLEXICA_ENDPOINT` |
| `VANE_SOURCES` | `PERPLEXICA_FOCUS_MODE` |
| `VANE_OPTIMIZATION_MODE` | `PERPLEXICA_OPTIMIZATION_MODE` |

### Fallback Configuration

Control what happens when Vane fails:

```bash
# Enable/disable Vane entirely
VANE_ENABLED=true

# Enable/disable fallback to Perplexity Sonar
RESEARCH_FALLBACK_ENABLED=true
```

## 📊 How It Works

### Research Flow

```
1. User submits fact-check request
2. Try Vane research (if VANE_ENABLED=true)
   ├─ Success: Use Vane results
   └─ Failure: Fallback to Perplexity Sonar (if RESEARCH_FALLBACK_ENABLED=true)
3. Continue with LLM analysis using research context
4. Return fact-check results
```

### Provider Discovery

Vane automatically discovers available AI providers:

1. Calls `/api/providers` on initialization
2. Finds providers with chat models (Groq, OpenAI, etc.)
3. Finds providers with embedding models (Transformers, etc.)
4. **Smart model selection**: Prefers general-purpose models like:
   - `llama-3.3-70b-versatile`
   - `llama-3.1-8b-instant`
   - Over specialized models (guards, whisper, etc.)

### Error Handling

The integration handles these failure scenarios gracefully:

- **Connection errors** - Falls back to Perplexity Sonar
- **Timeouts** - Falls back to Perplexity Sonar
- **API errors** - Falls back to Perplexity Sonar
- **Both providers fail** - Continues fact-checking with limited research context

## 🔍 Troubleshooting

### Vane Not Connecting

**Symptom**: Logs show "Vane failed: Failed to connect to Vane"

**Solutions**:
1. Check Vane is running: `curl http://localhost:3000/api/providers`
2. Verify `VANE_ENDPOINT` in `.env` matches your setup
3. If using Docker, ensure port 3000 is exposed

### No Chat Models Available

**Symptom**: Logs show "No chat models available from Vane provider"

**Solution**: This was fixed in the latest version. Update your code and restart:
```bash
git pull
# Restart backend server
```

### Requests Timing Out

**Symptom**: Vane requests timeout after 30 seconds

**Solutions**:
1. Increase timeout: `REQUEST_TIMEOUT=60` in `.env`
2. Use speed mode: `VANE_OPTIMIZATION_MODE=speed`
3. Check Vane has sufficient resources (CPU/RAM)

### Check Logs

View backend logs to see which provider is being used:

```
INFO - Attempting research with Vane
INFO - Initialized Vane providers - Chat: groq-api (llama-3.3-70b-versatile), Embedding: Transformers (...)
INFO - Vane research successful. Found X citations
```

Or if fallback occurs:
```
WARNING - Vane failed: ..., attempting fallback
INFO - Falling back to Perplexity Sonar
INFO - Perplexity Sonar research successful. Found X citations
```

## 🎯 Disabling Vane

To revert to Perplexity Sonar only:

```bash
# Option 1: Disable Vane entirely
VANE_ENABLED=false

# Option 2: Keep trying Vane but disable fallback
VANE_ENABLED=true
RESEARCH_FALLBACK_ENABLED=false  # Will return error if Vane fails
```

Restart the server after changing environment variables.

## 📈 Performance

Typical response times:

- **Vane (local)**: 3-5 seconds
- **Perplexity Sonar (API)**: 2-4 seconds
- **Total fact-check**: 5-10 seconds (including LLM analysis)

## 🔐 Security Notes

- Vane runs locally, so all searches are private
- No data is sent to external services (unless fallback to Perplexity Sonar)
- API keys for Perplexity are only used if fallback is enabled and triggered
- Vane doesn't require an API key for localhost deployment

## 📚 Additional Resources

- [Vane GitHub](https://github.com/ItzCrazyKns/Vane)
- [Vane API Documentation](https://github.com/ItzCrazyKns/Vane/blob/master/docs/API/SEARCH.md)
- [FakeCheck Backend Documentation](./README.md)

## 🆘 Getting Help

If you encounter issues:

1. Check the troubleshooting section above
2. Review backend logs for error messages
3. Test Vane directly: `curl http://localhost:3000/api/providers`
4. Open an issue on the FakeCheck repository
