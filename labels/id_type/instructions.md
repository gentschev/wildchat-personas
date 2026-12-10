# Labeling task: whose words are these, and how many writers?

You will see groups of messages that people (or programs) sent to a chatbot (ChatGPT, 2023-2025).
Each group comes from one network address, called an ID here. For each ID you see up to 15 of its
messages, picked at random and shown in time order. Long messages are cut off; the note
"[... N more characters]" says how much was cut.

Answer two separate questions about each ID. Pick exactly one answer to each.

## Question 1: source (where does the text come from?)

- **OWN** (Mostly their own words): most messages are written by the sender: questions, requests,
  follow-ups, chat. Pasting something now and then is fine if they also write their own requests
  around it.
- **PASTED** (Mostly pasted): most messages are copied material (homework or quiz questions,
  documents, code, articles) with little or none of the sender's own writing.
- **TEMPLATE** (Template or program): the same template with different slots filled in,
  machine-generated prompts, or a program feeding the chatbot. A person running a template by
  hand counts here.
- **UNCLEAR** (Can't tell): none of the above fits, or there is too little to tell.

## Question 2: writers (how many people wrote the sender's own words?)

Judge only from the sender's own writing: their wording, spelling, punctuation, habits and level
of English. Pasted material and template text say nothing about who sent them.

- **ONE** (One writer): the sender's own writing reads as one person throughout.
- **SEVERAL** (More than one writer): the sender's own writing changes clearly in voice,
  language or habits, as on a shared office or school address.
- **CANT_TELL** (Can't tell): too little of the sender's own writing to judge. This is the
  expected answer when the text is mostly pasted or from a template.

Topic decides neither question: a person asking about code or sex or homework is still writing in
their own words, and one person can ask about many unrelated things. Ignore whether the writing is
good.

## Output

Return one JSON object per ID, one per line (JSON Lines), and nothing else: no prose before or
after, no code fences.

{"id": "<the ID as given>", "source": "<OWN|PASTED|TEMPLATE|UNCLEAR>", "writers": "<ONE|SEVERAL|CANT_TELL>", "reason": "<one short sentence covering both answers>"}

Return a line for every ID in the input, in the same order.
