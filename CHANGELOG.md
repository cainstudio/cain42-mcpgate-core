# Changelog

## 0.5.0

- **Breaking (MG-17).** `gateway_signs=True` is removed. There is no longer a mode in which the gateway's own key can create an approval. An approval signed that way by an older version is refused.

## 0.4.0

Answers the third Grokbot audit (24 December 2026). Fixed and tested by CAIN; not yet retested by anyone else.

- **Breaking (MG-17).** `ApprovalStore` and `SQLiteApprovalStore` need `approver_keys`. The old mode, in which the gateway key can create approvals, must be chosen with `gateway_signs=True`.
- **Breaking (MG-06, MG-07).** The strictest matching rule wins, so an allow rule above a deny rule no longer switches it off. A deny for `*` without conditions still works as a fallback.
- **MG3-09.** Messages and policies with a repeated key, `NaN` or extreme nesting are refused. A repeated `method` key could be read differently by the upstream.
- Invisible characters inside a path no longer hide it from a deny rule.

## 0.3.0

**Security fixes.** Found by an outside audit of `2b224f6` on 2026-12-22, and by wider probing afterwards. Upgrade before relying on MCPGate.

- Look-alike methods (`Tools/Call`, `tools/call `, a fullwidth slash and others) reached the upstream unchecked. Only known, exact methods are forwarded now; all others are refused with -32601.
- `resources/read`, `resources/subscribe`, `resources/unsubscribe` and `prompts/get` were forwarded without a policy decision. They are now evaluated like tools with those names, so a default-deny policy blocks them until a rule allows them. **This can break existing setups.**
- Path rules could be bypassed with `..`, percent-encoding, backslashes, fullwidth dots and letter case. An allow rule on a path must now hold for every spelling of the value; deny and approval rules apply if any spelling matches, in any letter case.
- Messages with ambiguous keys (`method` and `Method`, `name` and `tool`) are refused.
- `policies/examples/safe-dev.json` allowed reading `.env`, because the broad allow came before the deny. Denies come first now.
- `verify_receipt` accepted receipts anyone could make. Set `MCPGATE_RECEIPT_KEY_FILE` (32 bytes or more) to sign receipts with HMAC-SHA256. **`verify_receipt` is now true only for signed receipts**; `check_receipt` tells authentic, unsigned and invalid apart.
- A test run with skipped or missing tests now fails, and `verify.sh` checks hashes, commit and the full suite.

- Approvals can require each approver's own Ed25519 signature (`approver_keys`, extra `signatures`). Without it the gateway signs approvals itself, and whoever holds the gateway key can make one.
- An approval left `EXECUTING` by a crash can now be found (`executing()`) and settled (`resolve()`). It never becomes usable again.

**0.1.0 and 0.2.0 have these defects and will not be patched.** Use 0.3.0.

Other changes:

- Added a deterministic terminal demo and real GIF recording.
- Added a reusable composite GitHub Action for policy validation and one-request evaluation.
- Added consumer-style Action examples and expanded release documentation.
- Clarified package publication status, proxy boundaries, receipts, and integration limitations.
- Switched official distribution to GitHub Releases with automated wheel, sdist, Twine,
  checksum, and clean-install validation.

## 0.1.0

- Initial open-core MCPGate policy engine, CLI, stdio proxy, and JSONL receipts.
