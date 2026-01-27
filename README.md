# AI Call Cost Analyzer

A CLI tool that helps developers optimize their AI API usage by analyzing codebases for inefficiencies and calculating estimated costs.

## Features

- 🔍 **Static Code Analysis**: Scan Python, JavaScript, and TypeScript files for AI API calls
- 💰 **Cost Estimation**: Calculate estimated costs based on token usage
- 🚀 **Optimization Suggestions**: Identify redundant calls, missing caching, and inefficient patterns
- 🎨 **Rich Output**: Colorful terminal output with actionable insights
- 📊 **JSON Export**: Export results for CI/CD integration
- ⚙️ **Configurable**: Customize pricing models and detection patterns

## Installation

```bash
pip install ai-call-cost-analyzer
```

Or from source:

```bash
git clone https://github.com/cladhog/ai-call-cost-analyzer.git
cd ai-call-cost-analyzer
pip install -e .
```

## Usage

### Basic Scan

```bash
ai-cost-analyzer scan /path/to/your/code
```

### With JSON Output

```bash
ai-cost-analyzer scan /path/to/code --json > report.json
```

### Specific File Types

```bash
ai-cost-analyzer scan /path/to/code --include py,js,ts
```

### Custom Pricing

```bash
ai-cost-analyzer scan /path/to/code --config custom-pricing.json
```

## Configuration

Create a `.ai-cost-analyzer.json` file in your project root:

```json
{
  "pricing": {
    "openai": {
      "gpt-4": {
        "input": 0.03,
        "output": 0.06
      },
      "gpt-3.5-turbo": {
        "input": 0.0015,
        "output": 0.002
      }
    },
    "anthropic": {
      "claude-3-opus": {
        "input": 0.015,
        "output": 0.075
      }
    }
  },
  "exclude_patterns": [
    "node_modules/*",
    ".venv/*",
    "build/*"
  ]
}
```

## What It Detects

### Redundant API Calls
Same prompt being sent to the same model multiple times without caching.

### Inefficient Model Usage
Using expensive models (GPT-4) when cheaper alternatives (GPT-3.5) would suffice.

### Missing Caching
Identical requests that could benefit from response caching.

### Token Waste
Longer-than-necessary prompts, redundant context, or excessive system messages.

## Example Output

```
🔍 Scanning /home/user/project...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 Summary
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Files analyzed: 23
API calls found: 47
Estimated monthly cost: $127.50

🚨 Issues Found
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️  15 redundant calls (potential savings: $45.00)
⚠️  8 inefficient model selections (potential savings: $32.00)
⚠️  12 missing caching opportunities (potential savings: $18.00)

💡 Optimizations
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. src/api.py:45 - Add caching for weather data fetch
2. src/models.py:23 - Consider gpt-3.5-turbo instead of gpt-4
3. src/utils.py:89 - Reduce system message length from 500 to 200 tokens
```

## How It Works

1. **Static Analysis**: Uses AST parsing to analyze code without running it
2. **Pattern Matching**: Identifies AI API calls using configurable patterns
3. **Token Estimation**: Estimates token count from string literals and variables
4. **Cost Calculation**: Multiplies estimated tokens by pricing models
5. **Optimization Detection**: Looks for common anti-patterns and inefficiencies

## CI/CD Integration

```yaml
# .github/workflows/cost-check.yml
name: AI Cost Check
on: [pull_request]
jobs:
  cost-analysis:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - run: pip install ai-call-cost-analyzer
      - run: ai-cost-analyzer scan . --json --fail-on-cost-increase 10%
```

## Roadmap

- [ ] Runtime tracing mode for actual API call monitoring
- [ ] Support for more AI providers (Cohere, AI21, etc.)
- [ ] Historical cost tracking
- [ ] Automatic code fixes for common issues
- [ ] Integration with cloud cost tools

## Contributing

Contributions welcome! Please read our contributing guidelines before submitting PRs.

## License

MIT License - see LICENSE file for details

## Support

- 📖 [Documentation](https://github.com/cladhog/ai-call-cost-analyzer/wiki)
- 🐛 [Issues](https://github.com/cladhog/ai-call-cost-analyzer/issues)
- 💬 [Discussions](https://github.com/cladhog/ai-call-cost-analyzer/discussions)
