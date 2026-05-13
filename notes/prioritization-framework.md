# Prioritization Framework: Track 1 Developer Tools

I ranked these mostly by how much real developer pain I could touch directly, how easy it was to test the product hands-on, and whether the workflow felt meaningfully different from just “use an LLM API.” Market size matters, but for this project I cared more about whether I could build something, hit failure cases, and learn from the product under pressure.

## 1. BAML

BAML was my top choice because I could test it deeply in a real workflow: messy email in, structured object out, then compare it against raw JSON prompting. The pain is concrete because every developer building with LLMs eventually deals with malformed JSON, schema drift, enum weirdness, and silent semantic failures. It also fit BSV well because the question was not “is AI cool?” but “does this tool make AI work more reliable for actual work?”

## 2. Mem0

Mem0 is also close to the center of AI developer pain: agents need memory, and stuffing more context into prompts does not scale. I ranked it high because memory is becoming a core primitive for AI apps, but it is harder to test fairly in a short project because good memory quality only shows up over repeated interactions and longer time horizons. The workflow is differentiated, but the evaluation would need more careful setup than my BAML parser test.

## 3. Entire

Entire is interesting because AI coding is creating a new workflow problem: developers need to understand, audit, and preserve what agents did, not just review final diffs. I ranked it third because the market timing feels strong, but a short hands-on project would probably test the surface area more than the deeper value. It is a good BSV fit if the product really helps teams work with coding agents instead of just adding another dashboard.

## 4. Tigris Data

Tigris is solving a real infrastructure pain: AI work creates large datasets, model artifacts, logs, and experiments that need to move across clouds and regions without making storage miserable. I like the “Git-style workflows for data” angle because it maps to how developers already think. I ranked it below BAML/Mem0/Entire because it is more infrastructure-heavy, and my short project would not stress the product enough to judge the core storage claims.

## 5. Parasail

Parasail is pointed at a serious market problem: inference cost, GPU access, and model orchestration are painful for teams building AI products. The reason I did not rank it higher is that it is harder to test meaningfully without real traffic, cost constraints, and latency targets. It may be important, but my diligence would risk becoming a shallow API trial instead of a real workflow test.

## 6. Primitive

Primitive seems focused on controlled agent deployment in regulated or financial-services workflows, which is a real pain if the buyer is trying to move past AI pilots. I ranked it lower for this project because the most interesting claims are about governance, auditability, and production control, which are hard to validate alone in a small technical exercise. The BSV fit is plausible, but hands-on testing would need a realistic enterprise workflow, not just a toy agent.

## 7. Atuin

Atuin is a product I understand immediately because shell history is a daily developer annoyance, and better searchable/synced history can save real time. I ranked it lower because the pain is real but narrower than structured LLM outputs, agent memory, or AI coding workflow management. It improves developer work, but the AI angle is less central unless the product becomes a stronger context layer for agents.

## 8. Rasa

Rasa is mature and serious, especially for teams that need reliable conversational agents with business logic and control. I ranked it last not because it is weak, but because it is less ideal for this specific diligence project: the product surface is broad, enterprise-oriented, and harder to evaluate in a small hands-on build. For BSV’s “AI improving work” theme it fits, but I would need a full conversational workflow and deployment context to say something non-obvious.
