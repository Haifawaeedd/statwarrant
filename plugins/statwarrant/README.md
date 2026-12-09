# StatWarrant plugin

Use StatWarrant from ChatGPT or Codex to analyze statistical evidence and check claims. Start with the matching result's estimate and standard error or a confidence interval. Add the study's prespecified margin when asking about equivalence, importance, or non-inferiority.

## Local Codex

From this checkout, install StatWarrant with the MCP extra in a Python 3.10+ environment. Put `statwarrant-mcp` on the PATH available to Codex. The examples use StatWarrant 0.7.0.

```bash
python -m pip install ".[mcp]"
```

Open the repository in Codex and install StatWarrant from the repository marketplace. The provided configuration starts the server over standard I/O.

## ChatGPT

Use the [Hugging Face Docker recipe](../../deploy/huggingface-space/) for a hosted endpoint, or connect the local server through Secure MCP Tunnel for private development. In ChatGPT Plugins, select **Add custom MCP server** and connect to the HTTPS endpoint ending in `/mcp` or select the available tunnel. The repository's hosted recipe has no sign-in. Use public or synthetic examples on it. For unpublished material, connect a private endpoint or run the local server.

To package a plugin archive for an existing public endpoint, replace the example address below with that endpoint. The command packages the three manifest and skill files. Connecting, testing, and publishing the plugin are separate steps.

```bash
python plugins/statwarrant/build_plugin.py https://statwarrant.example.org/mcp
```

## Test prompts

- **Equivalence.** “The new method minus the old method is estimated at 0.0 exam points, with standard error 0.5. The prespecified equivalence margin was ±2 points. What does this support?” Expect practical equivalence within the declared margin.
- **Exact equality.** Use the same result and ask “Can I say there was exactly zero difference?” Expect a warning about the exact-equality claim.
- **Missing evidence.** “The primary result has p = 0.31. Can I claim equivalence?” Expect a request for a usable effect summary and a declared margin.
