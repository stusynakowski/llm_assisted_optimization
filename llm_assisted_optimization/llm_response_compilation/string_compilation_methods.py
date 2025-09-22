

# ...existing code...

import re
import json
import difflib
from typing import List, Optional, Dict, Any, Tuple


# ...existing code...

import ast
import types
from typing import Callable, Set





def compile_safe_numeric_function(
    expression: str,
    allowed_names: Optional[Set[str]] = None,
):
    """
    Validate 'expression' contains only safe numeric operations and compile to a callable.

    - Allowed AST nodes: Expression, BinOp, UnaryOp, Constant/Num, Name (if in allowed_names), Load
    - Allowed operators: + - * / // % **
    - Disallows: Call, Attribute, Subscript, Lambda, comprehensions, imports, etc.
    - If the expression references names, 'allowed_names' must be provided and include them.

    Returns (callable, source_str).
    The callable is invoked with keyword args for any variables used in the expression.
    Example:
      fn, src = compile_safe_numeric_function("a*2 + b/3", allowed_names={"a","b"})
      result = fn(a=10, b=6)
    """

    tree = ast.parse(expression, mode="eval")

    # allowed node and operator types
    allowed_nodes = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Constant,  # Py3.8+
        ast.Num,       # older Pythons
        ast.Name,
        ast.Load,
    )
    allowed_binops = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
    allowed_unaryops = (ast.UAdd, ast.USub)

    names_in_expr = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    if names_in_expr and not allowed_names:
        raise ValueError("Expression contains variable names; provide allowed_names set.")

    if allowed_names is not None:
        disallowed = names_in_expr - set(allowed_names)
        if disallowed:
            raise ValueError(f"Expression uses disallowed names: {sorted(disallowed)}")

    def _validate(node: ast.AST):
        if not isinstance(node, allowed_nodes):
            raise ValueError(f"Disallowed AST node: {node.__class__.__name__}")
        # specific checks for operator nodes inside BinOp/UnaryOp
        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, allowed_binops):
                raise ValueError(f"Disallowed binary operator: {node.op.__class__.__name__}")
        if isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, allowed_unaryops):
                raise ValueError(f"Disallowed unary operator: {node.op.__class__.__name__}")
        # disallow function calls, attribute access, subscripts explicitly
        if isinstance(node, (ast.Call, ast.Attribute, ast.Subscript, ast.Lambda, ast.Dict, ast.List, ast.Set, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.Comprehension)):
            raise ValueError(f"Disallowed construct: {node.__class__.__name__}")
        for child in ast.iter_child_nodes(node):
            _validate(child)

    _validate(tree)

    # compile sanitized AST to code object
    code_obj = compile(tree, "<safe_expr>", "eval")

    # build callable that only exposes provided variable names and no builtins
    def evaluator(**kwargs):
        # ensure provided kwargs match needed names
        if names_in_expr and set(kwargs.keys()) != names_in_expr:
            missing = names_in_expr - set(kwargs.keys())
            extra = set(kwargs.keys()) - names_in_expr
            parts = []
            if missing:
                parts.append(f"missing: {sorted(missing)}")
            if extra:
                parts.append(f"extra: {sorted(extra)}")
            raise TypeError("Incorrect keyword arguments for expression: " + "; ".join(parts))
        # further enforce allowed_names if given
        if allowed_names is not None and set(kwargs.keys()) - set(allowed_names):
            raise TypeError("Provided kwargs include names not in allowed_names")
        # safe eval: no builtins, only provided names
        safe_locals = dict(kwargs)
        result = eval(code_obj, {"__builtins__": None}, safe_locals)
        # return number (float or int)
        if not isinstance(result, (int, float)):
            raise TypeError("Expression did not evaluate to a numeric result")
        return result

    # also return a small source snippet for user inspection
    arg_list = ", ".join(sorted(names_in_expr)) if names_in_expr else ""
    source = f"def evaluate({arg_list}):\n    return ({expression})\n"

    return evaluator, source




def parse_response_for_classification(
    response: str,
    allowed_labels: List[str],
    fuzzy_threshold: float = 0.6
) -> Dict[str, Any]:
    """
    Parse an LLM response to extract a classification label and optional confidence.

    Returns dict:
      {
        "label": <matched_label or None>,
        "score": <float 0-1 or None>,
        "method": <which extraction method used>,
        "raw": <original response>
      }

    Strategies tried (in order):
      - JSON parsing (top-level string or fields named label/answer/prediction)
      - inside fenced code blocks
      - "Label: X" / "Answer: X" / "Prediction: X" patterns
      - plain-line exact match
      - fuzzy match against allowed_labels
      - confidence extraction from "xx%" or "0.xyz" forms
    """

    def extract_code_blocks(text: str) -> List[str]:
        return re.findall(r"```(?:\w*\n)?(.*?)```", text, flags=re.DOTALL)

    def try_json_parse(text: str) -> Optional[Dict[str, Any]]:
        try:
            obj = json.loads(text.strip())
            if isinstance(obj, str):
                return {"label": obj}
            if isinstance(obj, dict):
                # prefer common keys
                for key in ("label", "answer", "prediction", "class", "result"):
                    if key in obj:
                        return {"label": obj[key], **({ "score": obj.get("score") } if "score" in obj else {})}
                # fallback to first string-valued entry
                for k, v in obj.items():
                    if isinstance(v, (str, int, float)):
                        return {"label": v}
            return None
        except Exception:
            return None

    def find_label_in_text(text: str) -> Optional[Tuple[str, str]]:
        # try explicit key: value patterns
        m = re.search(r"\b(?:label|answer|prediction|class|result)\b\s*[:=-]\s*([^\n\r]+)", text, flags=re.I)
        if m:
            return m.group(1).strip(), "explicit_key"
        # try percent/score following label
        m2 = re.search(r"([^\n\r]+?)\s*\(\s*([0-9]{1,3}(?:\.[0-9]+)?\s*%|0\.\d+)\s*\)", text)
        if m2:
            return m2.group(1).strip(), "label_with_parentheses_score"
        # any single-line that equals a known label
        for line in (ln.strip() for ln in text.splitlines() if ln.strip()):
            if line.lower() in (lab.lower() for lab in allowed_labels):
                return line, "exact_line"
        return None

    def extract_confidence(text: str) -> Optional[float]:
        # percent like 85% or 85.2%
        m = re.search(r"([0-9]{1,3}(?:\.[0-9]+)?)\s*%", text)
        if m:
            val = float(m.group(1))
            return max(0.0, min(1.0, val / 100.0))
        # decimal probability 0.xyz or 1.0
        m2 = re.search(r"\b(0(?:\.\d+)?|1(?:\.0)?)\b", text)
        if m2:
            v = float(m2.group(1))
            if 0.0 <= v <= 1.0:
                return v
        return None

    original = response or ""
    # 1) try JSON in whole text
    json_try = try_json_parse(original)
    if json_try and "label" in json_try:
        label_candidate = str(json_try["label"]).strip()
        score = json_try.get("score") or extract_confidence(original)
        # fuzzy-map to allowed labels if needed
        best = difflib.get_close_matches(label_candidate, allowed_labels, n=1, cutoff=fuzzy_threshold)
        mapped = best[0] if best else label_candidate
        return {"label": mapped, "score": float(score) if score is not None else None, "method": "json", "raw": original}

    # 2) code blocks
    for block in extract_code_blocks(original):
        j = try_json_parse(block)
        if j and "label" in j:
            score = j.get("score") or extract_confidence(block)
            best = difflib.get_close_matches(str(j["label"]).strip(), allowed_labels, n=1, cutoff=fuzzy_threshold)
            mapped = best[0] if best else str(j["label"]).strip()
            return {"label": mapped, "score": float(score) if score is not None else None, "method": "code_block_json", "raw": original}
        kv = find_label_in_text(block)
        if kv:
            label_text, method = kv
            score = extract_confidence(block)
            best = difflib.get_close_matches(label_text, allowed_labels, n=1, cutoff=fuzzy_threshold)
            mapped = best[0] if best else label_text
            return {"label": mapped, "score": float(score) if score is not None else None, "method": f"code_block_{method}", "raw": original}

    # 3) patterns in full text
    kv = find_label_in_text(original)
    if kv:
        label_text, method = kv
        score = extract_confidence(original)
        best = difflib.get_close_matches(label_text, allowed_labels, n=1, cutoff=fuzzy_threshold)
        mapped = best[0] if best else label_text
        return {"label": mapped, "score": float(score) if score is not None else None, "method": method, "raw": original}

    # 4) fallback: try to find best fuzzy match from entire response
    words = re.findall(r"[A-Za-z0-9_+-]{2,}", original)
    candidates = set(words + allowed_labels)
    # score each allowed_label against the whole response (simple ratio via difflib)
    best = None
    best_ratio = 0.0
    for lab in allowed_labels:
        ratio = difflib.SequenceMatcher(None, lab.lower(), original.lower()).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best = lab
    if best and best_ratio >= fuzzy_threshold:
        return {"label": best, "score": None, "method": f"fuzzy_fulltext_{best_ratio:.2f}", "raw": original}

    # not found
    return {"label": None, "score": None, "method": "not_found", "raw": original}

# ...existing code...

def extract_between_tags(
    text: str,
    start: str,
    end: str,
    default: Optional[str] = None,
    *,
    first: bool = True,
    strip: bool = True
) -> Optional[str]:
    """
    Extract content between the first (or all) occurrence(s) of start and end.
    - If `first` is True (default) returns the first match or `default` if not found.
    - If `first` is False returns a list of matches (possibly empty) instead of a single string.
    - If `strip` is True (default) the returned string(s) are stripped of surrounding whitespace.
    """
    if text is None:
        return default if first else []

    if first:
        si = text.find(start)
        if si == -1:
            return default
        si += len(start)
        ei = text.find(end, si)
        if ei == -1:
            return default
        result = text[si:ei]
        return result.strip() if strip else result

    # find all non-overlapping occurrences
    results = []
    pos = 0
    while True:
        si = text.find(start, pos)
        if si == -1:
            break
        si += len(start)
        ei = text.find(end, si)
        if ei == -1:
            break
        fragment = text[si:ei]
        results.append(fragment.strip() if strip else fragment)
        pos = ei + len(end)
    return results



def extract_between_tags(
    text: str,
    start: str,
    end: str,
    default: Optional[str] = None,
    *,
    first: bool = True,
    strip: bool = True
) -> Optional[str]:
    """
    Extract content between the first (or all) occurrence(s) of start and end.
    - If `first` is True (default) returns the first match or `default` if not found.
    - If `first` is False returns a list of matches (possibly empty) instead of a single string.
    - If `strip` is True (default) the returned string(s) are stripped of surrounding whitespace.
    """
    if text is None:
        return default if first else []

    if first:
        si = text.find(start)
        if si == -1:
            return default
        si += len(start)
        ei = text.find(end, si)
        if ei == -1:
            return default
        result = text[si:ei]
        return result.strip() if strip else result

    # find all non-overlapping occurrences
    results = []
    pos = 0
    while True:
        si = text.find(start, pos)
        if si == -1:
            break
        si += len(start)
        ei = text.find(end, si)
        if ei == -1:
            break
        fragment = text[si:ei]
        results.append(fragment.strip() if strip else fragment)
        pos = ei + len(end)
    return results

