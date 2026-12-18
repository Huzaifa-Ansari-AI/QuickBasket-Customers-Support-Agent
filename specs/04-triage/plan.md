# Plan: Milestone M4 — Ticket Triage (Bonus 1)

- Spec: [spec.md](./spec.md)
- Branch: `bonus/triage`
- Dependencies: M3 (`feature/03-guardrails` merged)

## 1. Approach
Implement `TicketTriage` (Pydantic `BaseModel` using `Literal` constraints matching R16 & R19), `apply_priority_rules(triage, text)`, and `triage_message(text, model)` in `copilot/triage.py`. Write `>= 6` unit tests in `tests/test_triage.py` first using `FakeChatModel` structured output support, implement `copilot/triage.py`, wire `triage` subcommand in `copilot/cli.py`, and extend `evals/run_evals.py` to score triage categories on `cases.jsonl` (target >= 9/12).

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `tests/test_triage.py` | new | >= 6 tests covering R19–R23 (including `"shocked"` whole-word negative test) |
| `copilot/triage.py` | new | `TicketTriage`, `apply_priority_rules`, `triage_message` |
| `copilot/cli.py` | changed | Add `triage "message"` subcommand |
| `evals/run_evals.py` | changed | Add optional/integrated triage category scoring on `cases.jsonl` (G11) |

## 3. Functions & Contracts
- `TicketTriage(BaseModel)`: `category`, `priority`, `language`, `order_id: str | None = None`, `summary: str`, `needs_human: bool`.
- `apply_priority_rules(triage: TicketTriage, text: str) -> TicketTriage`
- `triage_message(text: str, model: BaseChatModel) -> TicketTriage`

## 4. Test Plan (`>= 6` tests in `tests/test_triage.py`)
- `test_R19_triage_message_calls_structured_output_once`
- `test_R20_order_id_extracted_and_normalized`
- `test_R21a_safety_word_escalates_to_urgent_and_human`
- `test_R21b_partial_word_shocked_does_not_escalate`
- `test_R22_legal_or_social_escalates_to_at_least_high`
- `test_R23_summary_single_line_max_120_chars`
- `test_R19_cli_triage_command`

## 5. Git Branch Strategy
Create `bonus/triage` from `main`, write failing tests first, implement `triage.py` and CLI integration, verify `uv run pytest`, update tasks, commit, PR & merge to `main`.

## 6. Definition of Done
- All `tests/test_triage.py` (`>= 6`) and full suite pass offline.
- `uv run python -m copilot.cli triage "..."` prints structured triage output cleanly.
