"""
Core analyzer for detecting AI API calls and estimating costs
"""

import ast
import re
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from enum import Enum


class AIProvider(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    COHERE = "cohere"
    UNKNOWN = "unknown"


class IssueType(Enum):
    REDUNDANT_CALLS = "redundant_calls"
    INEFFICIENT_MODEL = "inefficient_model"
    MISSING_CACHE = "missing_cache"
    TOKEN_WASTE = "token_waste"


@dataclass
class Pricing:
    """Pricing model for AI API calls"""
    input_price: float  # per 1k tokens
    output_price: float  # per 1k tokens


@dataclass
class APICall:
    """Represents a detected AI API call"""
    file_path: str
    line_number: int
    provider: AIProvider
    model: str
    method: str
    prompt_tokens: int
    estimated_tokens: int
    code_snippet: str = ""


@dataclass
class Issue:
    """Represents an optimization issue"""
    issue_type: IssueType
    file_path: str
    line_number: int
    description: str
    potential_savings: float
    suggestion: str
    code_snippet: str = ""


@dataclass
class AnalysisResult:
    """Complete analysis results"""
    files_analyzed: int
    api_calls: List[APICall]
    issues: List[Issue]
    total_estimated_tokens: int
    total_estimated_cost: float
    potential_savings: float


# Default pricing models (prices per 1K tokens)
DEFAULT_PRICING = {
    AIProvider.OPENAI: {
        "gpt-4": Pricing(0.03, 0.06),
        "gpt-4-turbo": Pricing(0.01, 0.03),
        "gpt-3.5-turbo": Pricing(0.0005, 0.0015),
        "gpt-3.5-turbo-16k": Pricing(0.0003, 0.0006),
    },
    AIProvider.ANTHROPIC: {
        "claude-3-opus-20240229": Pricing(0.015, 0.075),
        "claude-3-sonnet-20240229": Pricing(0.003, 0.015),
        "claude-3-haiku-20240307": Pricing(0.00025, 0.00125),
    },
    AIProvider.GOOGLE: {
        "gemini-pro": Pricing(0.00025, 0.0005),
    },
}

# Cheaper alternatives for optimization suggestions
CHEAPER_ALTERNATIVES = {
    ("openai", "gpt-4"): "gpt-3.5-turbo",
    ("openai", "gpt-4-turbo"): "gpt-3.5-turbo",
    ("anthropic", "claude-3-opus-20240229"): "claude-3-haiku-20240307",
    ("anthropic", "claude-3-sonnet-20240229"): "claude-3-haiku-20240307",
}


class StaticAnalyzer:
    """Static analyzer for detecting AI API calls in code"""

    def __init__(self, pricing: Optional[Dict] = None):
        self.pricing = pricing or DEFAULT_PRICING
        self.api_calls: List[APICall] = []
        self.issues: List[Issue] = []

    def analyze_directory(
        self,
        directory: str,
        file_patterns: List[str] = None,
        exclude_patterns: List[str] = None,
    ) -> AnalysisResult:
        """
        Analyze all files in a directory

        Args:
            directory: Path to analyze
            file_patterns: File patterns to include (e.g., ["*.py", "*.js"])
            exclude_patterns: Patterns to exclude (e.g., ["node_modules/*"])

        Returns:
            AnalysisResult with all findings
        """
        if file_patterns is None:
            file_patterns = ["*.py", "*.js", "*.ts", "*.jsx", "*.tsx"]
        if exclude_patterns is None:
            exclude_patterns = ["node_modules/*", ".venv/*", "venv/*", "build/*", "dist/*"]

        self.api_calls = []
        self.issues = []

        dir_path = Path(directory)
        files_scanned = 0

        for file_path in self._find_files(dir_path, file_patterns, exclude_patterns):
            try:
                if file_path.suffix == ".py":
                    self._analyze_python_file(file_path)
                elif file_path.suffix in [".js", ".ts", ".jsx", ".tsx"]:
                    self._analyze_javascript_file(file_path)
                files_scanned += 1
            except Exception as e:
                print(f"Error analyzing {file_path}: {e}")

        # Post-analysis to find patterns
        self._find_redundant_calls()
        self._find_inefficient_models()
        self._find_missing_caching()

        # Calculate totals
        total_tokens = sum(call.estimated_tokens for call in self.api_calls)
        total_cost = sum(
            self._calculate_cost(call) for call in self.api_calls
        )
        potential_savings = sum(issue.potential_savings for issue in self.issues)

        return AnalysisResult(
            files_analyzed=files_scanned,
            api_calls=self.api_calls,
            issues=self.issues,
            total_estimated_tokens=total_tokens,
            total_estimated_cost=total_cost,
            potential_savings=potential_savings,
        )

    def _find_files(
        self,
        directory: Path,
        include_patterns: List[str],
        exclude_patterns: List[str],
    ) -> List[Path]:
        """Find files matching patterns"""
        import fnmatch
        from pathlib import Path

        files = []
        for pattern in include_patterns:
            files.extend(directory.rglob(pattern))

        # Filter out excluded patterns
        filtered_files = []
        for file_path in files:
            skip = False
            for exclude in exclude_patterns:
                if fnmatch.fnmatch(str(file_path), exclude):
                    skip = True
                    break
            if not skip:
                filtered_files.append(file_path)

        return filtered_files

    def _analyze_python_file(self, file_path: Path):
        """Analyze a Python file for AI API calls"""
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        try:
            tree = ast.parse(content)
            lines = content.split("\n")

            for node in ast.walk(tree):
                # Look for import statements
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if "openai" in alias.name:
                            self._scan_for_openai_calls(tree, file_path, lines, node.lineno)
                        elif "anthropic" in alias.name:
                            self._scan_for_anthropic_calls(tree, file_path, lines, node.lineno)

                # Look for function calls
                if isinstance(node, ast.Call):
                    self._check_function_call(node, file_path, lines)

        except SyntaxError:
            # Skip files with syntax errors
            pass

    def _analyze_javascript_file(self, file_path: Path):
        """Analyze a JavaScript/TypeScript file for AI API calls"""
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            lines = content.split("\n")

        # Simple regex-based detection for JS/TS
        self._scan_js_for_api_calls(content, lines, file_path)

    def _scan_for_openai_calls(self, tree, file_path: Path, lines: List[str], import_line: int):
        """Scan for OpenAI API calls in Python code"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                # Check for openai.ChatCompletion.create()
                if self._is_openai_chat_call(node):
                    prompt_tokens, estimated = self._estimate_tokens_from_call(node, lines)
                    model = self._extract_model_name(node, lines) or "gpt-3.5-turbo"

                    call = APICall(
                        file_path=str(file_path),
                        line_number=node.lineno,
                        provider=AIProvider.OPENAI,
                        model=model,
                        method="chat.completions.create",
                        prompt_tokens=prompt_tokens,
                        estimated_tokens=estimated,
                        code_snippet=self._get_code_snippet(lines, node.lineno),
                    )
                    self.api_calls.append(call)

    def _scan_for_anthropic_calls(self, tree, file_path: Path, lines: List[str], import_line: int):
        """Scan for Anthropic API calls in Python code"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if self._is_anthropic_call(node):
                    prompt_tokens, estimated = self._estimate_tokens_from_call(node, lines)
                    model = self._extract_model_name(node, lines) or "claude-3-haiku-20240307"

                    call = APICall(
                        file_path=str(file_path),
                        line_number=node.lineno,
                        provider=AIProvider.ANTHROPIC,
                        model=model,
                        method="messages.create",
                        prompt_tokens=prompt_tokens,
                        estimated_tokens=estimated,
                        code_snippet=self._get_code_snippet(lines, node.lineno),
                    )
                    self.api_calls.append(call)

    def _scan_js_for_api_calls(self, content: str, lines: List[str], file_path: Path):
        """Scan JavaScript/TypeScript for API calls using regex"""
        # OpenAI patterns
        openai_patterns = [
            r"openai\.chat\.completions\.create",
            r"OpenAI\(\)",
            r"from ['\"]openai['\"]",
        ]

        # Anthropic patterns
        anthropic_patterns = [
            r"anthropic\.messages\.create",
            r"Anthropic\(\)",
            r"from ['\"]@anthropic-ai/sdk['\"]",
        ]

        all_patterns = openai_patterns + anthropic_patterns
        provider = AIProvider.UNKNOWN

        for i, line in enumerate(lines, 1):
            for pattern in all_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    provider = AIProvider.OPENAI if "openai" in pattern.lower() else AIProvider.ANTHROPIC
                    estimated = self._estimate_tokens_from_string(line)

                    call = APICall(
                        file_path=str(file_path),
                        line_number=i,
                        provider=provider,
                        model="unknown",
                        method="api_call",
                        prompt_tokens=estimated // 2,
                        estimated_tokens=estimated,
                        code_snippet=line.strip(),
                    )
                    self.api_calls.append(call)
                    break

    def _is_openai_chat_call(self, node: ast.AST) -> bool:
        """Check if a node is an OpenAI chat completion call"""
        if isinstance(node.func, ast.Attribute):
            if (node.func.attr == "create" and
                isinstance(node.func.value, ast.Attribute) and
                node.func.value.attr == "completions"):
                return True
        return False

    def _is_anthropic_call(self, node: ast.AST) -> bool:
        """Check if a node is an Anthropic API call"""
        if isinstance(node.func, ast.Attribute):
            if (node.func.attr == "create" and
                isinstance(node.func.value, ast.Attribute) and
                node.func.value.attr == "messages"):
                return True
        return False

    def _check_function_call(self, node: ast.Call, file_path: Path, lines: List[str]):
        """Check a function call for AI API patterns"""
        # This is a simplified check - in production you'd have more sophisticated detection
        pass

    def _estimate_tokens_from_call(self, node: ast.AST, lines: List[str]) -> Tuple[int, int]:
        """Estimate token count from an AST node"""
        # Simple estimation based on string literals
        estimated = 0
        for child in ast.walk(node):
            if isinstance(child, ast.Str):
                estimated += len(child.s) // 4  # Rough estimate: ~4 chars per token
            elif isinstance(child, ast.Constant) and isinstance(child.value, str):
                estimated += len(child.value) // 4

        # Assume 1.5x for response
        return estimated, int(estimated * 1.5)

    def _estimate_tokens_from_string(self, text: str) -> int:
        """Estimate token count from a string"""
        # Very rough estimation
        return len(text) // 4

    def _extract_model_name(self, node: ast.AST, lines: List[str]) -> Optional[str]:
        """Extract the model name from an API call"""
        # Look for model="..." in the code
        if node.lineno <= len(lines):
            line = lines[node.lineno - 1]
            model_match = re.search(r'model\s*=\s*["\']([^"\']+)["\']', line)
            if model_match:
                return model_match.group(1)
        return None

    def _get_code_snippet(self, lines: List[str], line_number: int) -> str:
        """Get a code snippet around a line"""
        start = max(0, line_number - 3)
        end = min(len(lines), line_number + 2)
        return "\n".join(lines[start:end])

    def _find_redundant_calls(self):
        """Find redundant API calls (same prompt, same model)"""
        call_signatures = {}
        for call in self.api_calls:
            signature = (call.provider.value, call.model, call.code_snippet[:100])
            if signature in call_signatures:
                # Found a duplicate
                call_signatures[signature] += 1
                if call_signatures[signature] == 2:  # First duplicate
                    savings = self._calculate_cost(call) * 0.9  # Assume 90% can be cached
                    self.issues.append(Issue(
                        issue_type=IssueType.REDUNDANT_CALLS,
                        file_path=call.file_path,
                        line_number=call.line_number,
                        description="Redundant API call detected",
                        potential_savings=savings,
                        suggestion="Consider implementing response caching for this API call",
                        code_snippet=call.code_snippet[:200],
                    ))
            else:
                call_signatures[signature] = 1

    def _find_inefficient_models(self):
        """Find uses of expensive models when cheaper alternatives exist"""
        for call in self.api_calls:
            key = (call.provider.value, call.model)
            if key in CHEAPER_ALTERNATIVES:
                alternative = CHEAPER_ALTERNATIVES[key]
                current_cost = self._calculate_cost(call)

                # Estimate cost with cheaper model
                cheaper_call = APICall(
                    file_path=call.file_path,
                    line_number=call.line_number,
                    provider=call.provider,
                    model=alternative,
                    method=call.method,
                    prompt_tokens=call.prompt_tokens,
                    estimated_tokens=call.estimated_tokens,
                )
                cheaper_cost = self._calculate_cost(cheaper_call)

                if cheaper_cost < current_cost:
                    savings = current_cost - cheaper_cost
                    self.issues.append(Issue(
                        issue_type=IssueType.INEFFICIENT_MODEL,
                        file_path=call.file_path,
                        line_number=call.line_number,
                        description=f"Using expensive model {call.model}",
                        potential_savings=savings,
                        suggestion=f"Consider using {alternative} instead (saves {savings:.2f})",
                        code_snippet=call.code_snippet[:200],
                    ))

    def _find_missing_caching(self):
        """Find calls that could benefit from caching"""
        # Look for repeated calls with similar patterns
        file_call_counts = {}
        for call in self.api_calls:
            key = (call.file_path, call.provider.value)
            if key not in file_call_counts:
                file_call_counts[key] = 0
            file_call_counts[key] += 1

            # If a file makes many calls to the same provider
            if file_call_counts[key] > 5:
                savings = self._calculate_cost(call) * 0.7
                self.issues.append(Issue(
                    issue_type=IssueType.MISSING_CACHE,
                    file_path=call.file_path,
                    line_number=call.line_number,
                    description=f"Multiple API calls to {call.provider.value} without caching",
                    potential_savings=min(savings, 10.0),  # Cap at $10
                    suggestion="Implement caching layer to reduce redundant API calls",
                    code_snippet=call.code_snippet[:200],
                ))
                file_call_counts[key] = -9999  # Don't report again for this file

    def _calculate_cost(self, call: APICall) -> float:
        """Calculate the cost of an API call"""
        if call.provider not in self.pricing:
            return 0.0

        if call.model not in self.pricing[call.provider]:
            return 0.0

        pricing = self.pricing[call.provider][call.model]
        input_cost = (call.prompt_tokens / 1000) * pricing.input_price
        output_cost = ((call.estimated_tokens - call.prompt_tokens) / 1000) * pricing.output_price
        return input_cost + output_cost
