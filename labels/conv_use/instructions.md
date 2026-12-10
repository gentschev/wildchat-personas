# Labeling task: where does the text come from, and what is the conversation for?

You will see conversations that people sent to a chatbot (ChatGPT, 2023-2025). For each
conversation you see only the person's messages, in order (up to 6). Long messages are cut off;
the note "[... N more characters]" says how much was cut.

Answer two separate questions about each conversation. Pick exactly one answer to each.

## Question 1: source (whose words are these?)

- **OWN**: the messages are the person's own writing: questions, requests, follow-ups, chat.
- **OWN_WITH_PASTE**: the person writes their own request or comments around material they pasted
  in (an essay, an email, code, a document, a question).
- **PASTED**: the messages are mostly copied material with little or none of the person's own
  writing: homework or quiz questions, articles, documents, code, product lists. Short questions
  worded like a textbook, worksheet or test (multiple choice, fill in the blank, numbered
  problems) count as pasted.
- **TEMPLATE**: a prompt template or machine-generated prompt with slots filled in (for example a
  long fixed instruction block for an image generator), whether a program or a person ran it.
- **UNCLEAR**: too little to tell, or too hard to tell.

## Question 2: use (what is the conversation for?)

- **WORK**: tasks for a paid job or the person's own business: work emails and reports, marketing
  copy, code or analysis for an employer or client, replies to customers, lesson plans written by
  a teacher, listings written by a real estate agent. Freelance work and side businesses count.
- **STUDY**: coursework for a class or credential: homework, essays, exam preparation, explaining
  course material. Questions in the form of a quiz or test (multiple choice, short answer, fill in
  the blank, numbered problems) count here even when no class is mentioned.
- **JOB_SEARCH**: looking for a job: resumes, cover letters, applications, interview practice,
  salary negotiation, choosing between offers.
- **PERSONAL**: everything else done for oneself: hobbies, games, role-play, creative writing for
  fun, health, relationships, shopping, travel, cooking, personal finances and taxes, general
  curiosity, and learning on one's own outside any course.
- **UNCLEAR**: the messages do not show what they are for, or it is too hard to tell which of the
  uses above it is.

Judge what the conversation is for, not its subject. A coding question can be work, study or a
hobby. Use the clues the person gives (a boss, a client, a company, a class, an assignment, a
grade, a due date, "my kids", "for fun") and otherwise the most likely purpose. Ignore whether the
writing is good and how sensitive the topic is.

## Output

Return one JSON object per conversation, one per line (JSON Lines), and nothing else: no prose
before or after, no code fences.

{"id": "<the conversation ID as given>", "source": "<OWN|OWN_WITH_PASTE|PASTED|TEMPLATE|UNCLEAR>", "use": "<WORK|STUDY|JOB_SEARCH|PERSONAL|UNCLEAR>", "reason": "<one short sentence covering both answers>"}

Return a line for every conversation in the input, in the same order.
