# Show Your Work: How I Used Codex CLI

I started with a pretty ambiguous question: is BAML actually better than raw JSON prompting?

That sounds simple, but it is easy to answer badly. I could have just read the docs, made a clean demo, and said “typed outputs are good.” That would not have taught me much. I wanted to know where BAML helps when the input is messy and the model is under pressure.

Codex first helped me narrow the project into something concrete: a healthcare billing email parser. That gave me an actual workflow instead of a generic product summary. The input would be messy emails, and the output would be a structured intake object. Then I could compare BAML against a raw OpenAI JSON baseline.

The most useful turn was asking Codex to design failure cases instead of happy-path demos. The test cases became much better once they included missing payer, conflicting dates, two billing issues in one email, collections deadlines, missing patient name, and possible duplicate billing / fraud. Those are the cases that make the project feel like diligence instead of a toy demo.

I used Codex to generate a lot of the code: the BAML runner, the raw JSON baseline, the comparison script, and the notes scaffolding. But I still had to make the product judgment calls. I decided what kinds of messiness mattered. I decided that collections should count as urgent. I decided that duplicate billing and fraud language should trigger human review. I also decided that valid JSON is not enough if the model invents a payer or silently merges two separate billing issues.

Some things did not make the final project. I did not build a bigger benchmark. I did not add OpenAI structured outputs. I did not add Instructor or a full Pydantic-only baseline. I also did not redesign the schema to support multiple billing issues, even though one of the test cases clearly shows that the current single-intake schema is limited.

That is probably the biggest thing I learned: the question is not just whether BAML can return valid JSON. The better question is whether it turns a prompt into something closer to software: typed, inspectable, testable, and versioned.

Next steps would be to test 50-100 cases instead of 10 and compare BAML against stronger baselines: OpenAI structured outputs, Pydantic validation, and maybe Instructor. I would also add a direct `needs_human_review` field and a multi-issue schema, because those came up naturally from the failure cases.

Codex was useful mostly as a fast pair programmer and pressure tester. It helped me move from a vague diligence idea to a working project structure. The important part was not letting it only build the happy path.
