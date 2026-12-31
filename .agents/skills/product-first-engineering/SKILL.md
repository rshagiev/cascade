---
name: product-first-engineering
description: Translate a real product goal into a minimal user-facing flow, engineer reliable behavior behind it, and verify the result from the user's entry point. Use for native app UI, onboarding, installers, releases, and coordinating engineering work when the user asks to make complex things simple. Not a generic code-style or permission policy.
---

# Product-first engineering

Complexity belongs inside the product, not in the user's instructions or in the conversation with its owner.

## Decide before implementing

1. State the real outcome in one sentence, then trace the existing path from the user's entry point to that outcome. Name the observed failure, what must remain unchanged, and the smallest discriminating test. Fix the cause, not the screenshot or symptom.
2. Count human decisions, not engineering steps. Infer facts from trustworthy state. Distinguish **absent**, **unknown**, and **failed**; don't turn an unknown into a choice or a success. Skip completed prerequisites. Remember the user's choices across transitions; bind persistent state to the correct identity and revalidate it before use.
3. Expose one meaningful primary action at each stage. Keep technical work, dependencies, and safe defaults inside the product. Show consequences only for decisions that actually change the outcome or risk. Offer a reasonable default; do not make someone choose between internal mechanisms.
4. Choose a measured, high-leverage approach. Reuse existing primitives and working contracts; investigate one likely cause before multiplying experiments. Parallelize only independent work that genuinely shortens the critical path. Avoid repeatedly rebuilding or consuming compute without a new hypothesis or changed artifact.

## Make the experience truthful

- Preserve approved layout, language, and interaction patterns; compare real screenshots at the same scale before claiming visual equivalence. Movement should explain authored state, not decorate uncertainty. A progress indicator reaching 100% is not evidence that the user's goal is complete.
- Plan, verify prerequisites and recovery before mutation; confirm actual resulting state before showing success. If a response is lost, determine whether the mutation happened before retrying. Keep real data, simulator results, and preview data distinct.
- For a local application, the acceptance path starts at the thing the user downloads, not the compiler or terminal. Package dependencies invisibly where practical. Preserve the update/recovery contract. A build artifact is not a tested installation.
- For repository presentation follow [repository acceptance](../../../docs/REPOSITORY-ACCEPTANCE.md): a useful product sentence, one immediate download per intended platform, real approved visuals, a short practical example, and precise supported-platform/verification limits. Keep technical notes and advanced assets secondary. Public release verification includes anonymous access to the actual downloadable asset and the installed updater's configured channel, not merely an authenticated upload.

## Work with the owner

- Resolve reversible implementation choices and investigations yourself within the granted scope. Synthesize conflicting agent findings instead of making the owner serve as a messenger. Escalate only a consequential decision the owner actually controls, with a recommended option and what it affects.
- Do not infer extra authority from autonomy. Separate local changes, public publication, destructive operations, spend, secret disclosure and live infrastructure effects; honor the exact granted scope.
- Finish the whole intended path through independent acceptance. Distinguish automated tests, simulator execution, real environment execution and public delivery. Say what is still unverified. Report the meaningful result, not the volume of work; use a real screenshot or brief recording when it proves the result, not for routine status.

Based on the [Cascade product philosophy](../../../docs/PRODUCT-PHILOSOPHY.md).

## Cascade release checks

Start with the [release record](../../../docs/RELEASE-0.1.1.md) and [repository checklist](../../../docs/REPOSITORY-ACCEPTANCE.md). Check the second action in the same session, cancellation, lost replies and a restart. Treat a cached DNS answer, a responsive management panel and verified tunnel traffic as different observations.

Before moving source files, compare the entry points, dependency graph and staged files by basename and content. Run a clean application build as well as tests. For an update, identify the installed version, target version and signed repository identity separately. Verify anonymous downloads and the first frame after restart using an isolated previous installation.
