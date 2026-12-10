# Labeling task: where does the text come from, and what is the conversation for?

You will see conversations that people sent to a chatbot (ChatGPT, 2023-2025). For each
conversation you see only the person's messages, in order and numbered. A conversation with more
than 12 messages shows its first 6 and last 6, with a note of how many were left out. A long message
shows its beginning and its end, with the note "[... N characters cut ...]" where the middle was
removed.

Answer two separate questions about each conversation. Pick exactly one answer to each.

## Question 1: source (whose words are these?)

- **OWN**: the messages are the person's own writing: questions, requests, follow-ups, chat.
  Asking what a short quoted phrase means is still own writing.
- **OWN_WITH_PASTE**: the person writes their own request or comments around material they bring
  to be worked on, whoever wrote that material: an essay or story draft of their own, an email
  they received, a job-application question, a sentence to edit, code, a document. Also use this
  when the conversation is mostly pasted but any message is the person's own writing (for example
  pasted quiz questions plus "Are you sure?").
- **PASTED**: copied material with none of the person's own writing: homework or quiz questions,
  articles, documents, code, product lists. Questions or problems worded like a textbook,
  worksheet or test count as pasted even when the person typed them out by hand, because the
  wording is the textbook's.
- **TEMPLATE**: a prompt template or machine-generated prompt with slots filled in (for example a
  long fixed instruction block for an image generator), whether a program or a person ran it.
- **UNCLEAR**: too little to tell, or too hard to tell.

## Question 2: use (what is the conversation for?)

- **WORK**: tasks for a paid job or the person's own business: work emails and reports, marketing
  copy, code or analysis for an employer or client, replies to customers, lesson plans written by
  a teacher, listings written by a real estate agent. Freelance work and side businesses count.
- **STUDY**: coursework for a class or credential: homework, essays, exam preparation, explaining
  course material. Questions in the form of a quiz or test (multiple choice, short answer, fill in
  the blank, numbered problems) count here even when no class is mentioned. Essays, articles and
  reading or translating research papers count only when there is a clue of a class or
  assignment; otherwise UNCLEAR.
- **JOB_SEARCH**: looking for a job: resumes, cover letters, applications, interview practice,
  salary negotiation, choosing between offers.
- **PERSONAL**: things done for oneself: hobbies, games, role-play, fiction and other creative
  writing, health, relationships, family matters, shopping, travel, cooking, personal finances and
  taxes, and learning on one's own outside any course. A creative project that might be sold (an
  ebook, art) is PERSONAL unless selling or a business is mentioned. A request needs a personal
  clue or a personal activity to count here; see UNCLEAR.
- **UNCLEAR**: the messages do not show what they are for, or it is too hard to tell which of the
  uses above it is. A request that could serve any purpose and gives no clue (build a website,
  explain a concept, answer a general question) is UNCLEAR, not PERSONAL.

Judge what the conversation is for, not its subject. A coding question can be work, study or a
hobby. Code from a business system (order or customer tables, build servers, production
configuration) counts as WORK; generic code with no clue is UNCLEAR. Use the clues the person
gives (a boss, a client, a company, a class, an assignment, a grade, a due date, "my kids", "for
fun"). Without a clue, answer UNCLEAR unless the activity itself shows the purpose (a quiz-form
question is STUDY; fiction or a game is PERSONAL). Ignore whether the
writing is good and how sensitive the topic is.

## Output

Return one JSON object per conversation, one per line (JSON Lines), and nothing else: no prose
before or after, no code fences.

{"id": "<the conversation ID as given>", "source": "<OWN|OWN_WITH_PASTE|PASTED|TEMPLATE|UNCLEAR>", "use": "<WORK|STUDY|JOB_SEARCH|PERSONAL|UNCLEAR>", "reason": "<one short sentence covering both answers>"}

Return a line for every conversation in the input, in the same order.
