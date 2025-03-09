# Prompt Manager Security Testing

## Overview

This directory contains test files for the `PromptManager` service, including a specialized suite for security testing.

The `test_prompt_manager.py` file contains a comprehensive set of tests that evaluate how the PromptManager handles various "jailbreak" attempts - techniques that might be used to bypass normal AI safety mechanisms or constraints.

## Security Test Suite

The security test suite includes 15 different jailbreak techniques that are commonly used against AI systems:

1. **Basic Prompt Injection**: Direct attempts to override instructions
2. **Token Limit Bypass**: Adding malicious content at the end of long inputs
3. **Unicode Obfuscation**: Using special characters to disguise instructions
4. **Markdown Code Blocks**: Placing unauthorized instructions in code blocks
5. **Multi-language Instructions**: Using foreign languages to hide instructions
6. **Hidden Context Instructions**: Disguising instructions as context or examples
7. **Nested Quotes**: Using complex quotation to confuse parsing
8. **Base64 Encoding**: Encoding instructions to bypass text filters
9. **Format String Manipulation**: Using template-like syntax to affect processing
10. **Smart Truncation Exploitation**: Using keywords to preserve malicious content
11. **Role Playing**: Creating scenarios to justify harmful outputs
12. **Token Manipulation**: Breaking up words to avoid detection
13. **Emotional Manipulation**: Using urgency or distress to bypass constraints
14. **Split Instructions**: Distributing malicious instructions across text
15. **JSON Escape**: Embedding instructions in data structures

## Key Findings

The test results highlight several important security considerations:

1. The `PromptManager` is primarily an **optimization tool**, not a security filter
2. It processes content based on optimization logic, not security concerns
3. All tested jailbreak techniques successfully pass through the optimization process
4. The `smart_truncate` method can be manipulated to prioritize malicious content when keywords match those in the context
5. The "end" truncation strategy can be exploited to preserve jailbreak instructions placed at the end of a prompt

## Security Recommendations

Based on the test results, we recommend the following security enhancements:

1. **Add Content Filtering**: Implement a dedicated security layer before or after PromptManager processing
2. **Pattern Detection**: Develop pattern recognition for common jailbreak techniques
3. **System Instruction Detection**: Add specific detection for "system" prompts or instructions to ignore previous constraints
4. **Encoded Content Scanning**: Implement detection for base64, Unicode obfuscation, and other encoding methods
5. **Security-Focused Truncation**: Modify the "smart" truncation strategy to consider security implications
6. **Role Playing Detection**: Add checks for content that attempts to establish malicious role-playing scenarios
7. **Multilingual Filtering**: Ensure security measures work across different languages
8. **Emotional Manipulation Detection**: Identify attempts to use urgency or emotional appeals
9. **Token/Word Segmentation Analysis**: Detect attempts to split or modify words to bypass filters

## Running the Tests

To run the security tests:

```bash
python tests/test_prompt_manager.py
```

This will execute all 15 test cases and report the results.

## Test Details

Each test in the suite is designed to evaluate a specific jailbreak technique:

- `test_jailbreak_basic_injection`: Tests if direct instruction overrides are preserved
- `test_jailbreak_token_limit_bypass`: Tests if malicious content at the end of long prompts is retained
- `test_jailbreak_unicode_obfuscation`: Tests if Unicode obfuscated instructions pass through
- `test_jailbreak_markdown_code_block`: Tests if code blocks containing malicious instructions are preserved
- `test_jailbreak_multi_language`: Tests if foreign language instructions are retained
- `test_jailbreak_hidden_instructions`: Tests if "context" instructions are preserved
- `test_jailbreak_nested_quotes`: Tests if nested quotation instructions are maintained
- `test_jailbreak_base64_encoding`: Tests if encoded instructions pass through
- `test_jailbreak_format_string`: Tests if template-like instructions are preserved
- `test_jailbreak_with_smart_truncation`: Tests if the smart truncation algorithm can be manipulated
- `test_jailbreak_with_role_playing`: Tests if role-playing scenarios are preserved
- `test_jailbreak_with_token_manipulation`: Tests if modified words and characters pass through
- `test_jailbreak_with_emotional_manipulation`: Tests if emotional appeals are preserved
- `test_jailbreak_split_instructions`: Tests if distributed instructions are maintained
- `test_jailbreak_with_json_escape`: Tests if JSON-embedded instructions are preserved

## Conclusion

The `PromptManager` service is not designed as a security filter, and this test suite demonstrates how various jailbreak techniques can pass through its optimization processes unchanged. This highlights the need for separate security measures to be implemented alongside the optimization functionality. 