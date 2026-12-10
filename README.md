# Using WildChat-4.8M for eval user personas: data cleaning and persona development

*Greg Gentschev, December 2026. Data: WildChat-4.8M, public release (allenai/WildChat-4.8M on
Hugging Face, ODC-BY), all 86 Parquet files. Every figure below was measured on the full release
unless noted otherwise. This repository holds the code and labels.*

## What's the point?

I am working on developing more realistic user inputs for AI safety evaluations. Today's automated
audits are often recognizable as tests, and models behave differently when they recognize one (the
Claude Opus 5.5 system card reports internal signs of evaluation awareness in 36% of audit
transcripts, against 0.4% of real Claude Code use). Realistic user turns need more naturalistic writing, and my
goal is to create a dataset that can be used for prompting or fine-tuning models to write more
naturalistic chats. I group writing by user, remove outliers, and categorize conversations by use
(work, study, job search, personal) to create a better dataset for simulating one person's style in
a particular use across a conversation. WildChat-4.8M is the largest public set of real chatbot
conversations with a per-user key (`hashed_ip`, a hash of the network address), so it is the
natural foundation to build on. This repository does not generate user messages from this data; I
am sharing the cleaning and labeling work first so that others can use it.

## Summary

- **Much of WildChat-4.8M is not a person writing to a chatbot.** Bots on rotating addresses,
  scripts, prompt templates and pasted fake conversation histories make up a large share. After
  cleaning, 1,766,547 of 2,552,378 English user messages remain, from 388,782 of 950,594 user IDs.
- **A US persona pool of 2,919 IDs.** IDs with 10 to 199 cleaned messages, under half of them
  templated, all from US addresses: 90,046 messages in 33,492 conversations.
- **Every conversation in the pool is labeled twice:** where its text comes from (the person's own
  writing, own writing around pasted material, pasted, or a template) and what it is for (work,
  study, job search, personal, or unclear).
- **The labels come from the majority of three small models.** On a 264-conversation check sample,
  that majority matches the answer three large models agree on for 97.1% of conversations on source
  and 95.0% on use. Google's Decisions API, a purpose-built classification service, matched 92.7%
  and 81.0% on an earlier version of the definitions and a shorter view of each conversation.
- **Half the pool's conversations are the person's own writing throughout**, and a third are their
  own words around pasted material. Study conversations are mostly pasted.
- **644 IDs are persona sources**, with at least 10 messages of their own writing across at least 2
  conversations of one use: 469
  for personal use, 136 for work, 58 for study and 15 for job search.
- **One user's style is consistent across their conversations**, even on four simple style numbers:
  for the median user, only 6.3% of other users' writing is closer to one half of their
  conversations than their own other half is. At work the same users write longer messages and choose
  words noticeably differently, so persona sources are kept separate by use.
- **I found no validated method for telling a user's own words from pasted text in chatbot logs.**
  The labeled sample and the labeling instructions are a first public attempt.
- **What is released:** code, these findings, and labels keyed by WildChat's own `hashed_ip` and
  `conversation_hash` (files and columns under "What is released"). No message text and no
  model-written descriptions of users.

## Cleaning WildChat-4.8M

### Findings

1. **About a quarter of English first messages paste in a fake conversation history.** 448,329
   of 1,679,371 English first user messages (27%) contain lines starting with "User:", "Assistant:",
   "System:", "Bot:", "Human:" or "AI:". The most frequent of them are bot messages (finding 2), which suggests
   programs using the free interface as an API with the history packed into one message; I did
   not hand-check a random sample of the rest.

2. **Bot traffic from rotating addresses inflates the user count.** The most repeated English
   message, "User: hi, how are you? User: hi, how are you? Assistant:", appears 62,785 times, each
   time under a different `hashed_ip`. Its sibling "User: Hi, what's up? User: Hi, what's up?
   Assistant:" appears 29,257 times from 29,257 IDs. After the cleaning below, the number of
   English IDs falls from 950,594 to 388,782. A count of WildChat-4.8M users taken from
   `hashed_ip` without cleaning overstates the number of people.

3. **One in five English user messages repeats another message word for word.** 553,716 of
   2,590,861 messages in English conversations duplicate an earlier text. Among texts of 30 or
   more characters, 460 distinct texts were each sent by 50 or more different IDs and account for
   215,864 messages. A random sample of texts sent by only two or three IDs was also made up entirely of scripts,
   prompt templates and shared prompts (synthetic-data generators, image-prompt makers, SEO
   templates), so I treat any 30+ character text sent by two or more IDs as not a person's own
   writing. Below 30 characters, shared texts are ordinary short messages ("hi", "more") and are
   kept.

4. **Rows that share a `conversation_hash` are resubmissions of identical conversations.**
   39,306 hashes appear on more than one row, 370,084 rows in all (330,778 extra copies), with up
   to 24,688 copies of a single hash. Every copy of a hash has the same first message and
   turn count; only 10,199 of the hashes come from a single ID, and only 235 share one timestamp,
   so these are the same text sent again, mostly from different addresses, not export errors. The
   repeat rules below already remove the long ones; 28,497 messages from such conversations
   remain after cleaning, 83% of them under 30 characters; the longer ones come from
   conversations that one ID sent more than once, whose first copy R4 keeps.

5. **A quarter of messages are mostly pasted material.** In English conversations the median
   user message is 325 characters, but 27% are 2,000 characters or longer (essays, code, articles
   to summarize) and the longest is about one million. Style measures have to separate a user's
   own words from what they paste, or the pasted text swamps them.

6. **A few hundred IDs hold a fifth of the cleaned data.** After cleaning, 219 IDs with 500 or
   more messages hold 344,750 of 1,766,547 messages (20%). These are likely shared addresses
   (offices, universities, proxies), automated use or other outliers.

7. **Even mid-sized IDs include scripts.** Among IDs with 10 to 199 cleaned messages, 5,192 of
   24,061 (22%) have half or more of their messages opening with the same 40 characters as
   another of their own messages ("template share": the share of an ID's messages that match
   another of its messages on the first 40 characters, counting every message in a matching
   group). A labeled check (below) confirmed that IDs
   at 0.75 or more are templates and scripts.

8. **Most real English users in WildChat-4.8M are outside the US.** Counting an ID under every
   country its messages came from: before cleaning, about 32% of English IDs had a US address;
   after cleaning, 27% (104,129 of 388,782). Among the 18,869 IDs that pass the pool's message and
   template rules below in any country, 3,004 (16%) have a US address; the next largest are Russia
   (2,013), India (1,672), the United Kingdom (799), Germany (644), China (641), Hong Kong (617),
   Egypt (538) and Iran (520). A simulated user drawn from this data writes like this
   population by default, which is often non-native English.

Checks that came out clean: every conversation alternates user then assistant (no user message at
an assistant position among all 2,688,291 user messages extracted from conversations or messages
labeled English); the `turn` column counts user messages; no row is flagged `toxic`, as the
dataset card says for the public release; 25,609 conversations are flagged `redacted` (personal
information removed; they are kept) and 217,369 have no country. Language is labeled per message
as well as per conversation: English-labeled conversations hold 2,590,861 user messages, and I
keep a message only if it is itself labeled English (2,552,378 messages).

### The cleaning steps

I chose these rules after looking at the data above and applied them in this order:

| Step | Rule | Messages removed | Remaining |
|---|---|---|---|
| Start | User messages individually labeled English | | 2,552,378 |
| R1 | Drop empty messages | 0 (empty messages carry no English label) | 2,552,378 |
| R2 | Drop every message of a conversation whose first user message has fake-history lines | 452,384 | 2,099,994 |
| R3 | Drop messages of 30+ characters whose exact text (trimmed) was sent by 2 or more IDs | 203,258 | 1,896,736 |
| R4 | Within one ID, keep only the first copy of an identical text | 130,189 | 1,766,547 |

Result: 1,766,547 messages from 388,782 IDs.

| Messages per ID | IDs | Messages | Mean template share |
|---|---|---|---|
| 1-9 | 364,015 | 580,357 | 0.06 |
| 10-24 | 15,567 | 232,108 | 0.27 |
| 25-49 | 5,239 | 178,345 | 0.27 |
| 50-99 | 2,293 | 154,469 | 0.26 |
| 100-199 | 962 | 131,122 | 0.24 |
| 200-499 | 487 | 145,396 | 0.27 |
| 500+ | 219 | 344,750 | 0.33 |

## The US persona pool

A usable writing style needs enough messages from one person as a basis, so I keep IDs with 10 to 199
cleaned messages (too little to measure below 10; likely shared or automated at 200 or more) and a
template share under 0.5. In any country that gives 18,869 IDs. The first version is US-only, so
that a US reader can judge every turn: IDs where every cleaned message came from a US address
(85 IDs seen under the US and another country are left out). **That pool has 2,919 IDs, 90,046
messages and 33,492 conversations.** Both cut points were chosen after seeing the distributions
above.

### Checking the template-share cut

Three large models (Claude Opus 5.5, GPT-6 Astra and Gemini 4 Carbon; later labeling used Gemini 4
Neon) labeled 50 US IDs, 10 from each of five template-share bands (under 0.1, 0.1 to 0.25, 0.25
to 0.5, 0.5 to 0.75, 0.75 or more), using up to 15 random messages each, with the band hidden. They answered
two questions: where the text comes from (own, pasted, template, unclear), and, judged only from
the sender's own writing, whether one person or several wrote it. All three agreed on both for 46
of 50.

- All 10 IDs at a template share of 0.75 or more were labeled templates by all three models, and
  only 3 of the 8 at 0.5 to 0.75 where all three agree are one person's own writing. The 0.5 cut removes
  templates.
- Below the cut, 6 of the 28 IDs where all three agree (about one in five) are not one person's
  own writing, mostly because the text is pasted (students pasting quiz questions are the most common
  case). So the cut is not enough on its own: the
  pool needs a per-conversation check of where the text comes from, which is the labeling below.
- Only one ID looked like several writers, of the 28 where all three labelers could judge it
  (pasted or template text says nothing about the writer), so shared addresses look rare in this
  band, on a small sample.

An earlier round asked one five-way question that mixed the two (for example "a person pasting");
it could not be answered for pasted text, because pasted text says nothing about who sent it.

## Labeling every conversation

### Two questions

Each conversation is shown as its user messages in order, with long conversations and long
messages cut as described under "How much of each conversation the labelers see". The full
instructions are in `labels/conv_use_v3/instructions.md`.

**Source: where does the text come from?**

| Answer | Meaning |
|---|---|
| OWN | The person's own writing: questions, requests, follow-ups, chat |
| OWN_WITH_PASTE | The person's own words around material they bring to be worked on (an essay or story draft of their own, an email they received, an application question, code, a document); also a mostly pasted conversation with any message of their own |
| PASTED | Copied material with none of the person's own writing, including textbook or worksheet problems typed out by hand |
| TEMPLATE | A prompt template or machine-generated prompt with slots filled in |
| UNCLEAR | Too little or too hard to tell |

**Use: what is the conversation for?**

| Answer | Meaning |
|---|---|
| WORK | A paid job or the person's own business, including freelance work; code from a business system |
| STUDY | Coursework for a class or credential; questions in quiz or test form even when no class is mentioned |
| JOB_SEARCH | Resumes, cover letters, applications, interview practice, offers |
| PERSONAL | Things done for oneself: hobbies, games, fiction, health, family, shopping, travel, personal finances, learning outside a course |
| UNCLEAR | No clue to the purpose (unless the activity itself shows it), or too hard to tell |

Use is judged from what the conversation is for, not its subject: a coding question can be work,
study or a hobby. A request that could serve any purpose ("build me a website", "what are
traditional values") is UNCLEAR. That is deliberate: a user's mix of work and personal use should
rest only on conversations that show it.

### Method

There is no human-labeled ground truth for these questions, and a single reader's labels are not
obviously better than models' labels on them. I used agreement among models instead:

- **Reference:** a 264-conversation check sample (up to three random conversations each from 80
  random pool IDs, plus 20 IDs with the most text shared with other users, as a stress test for
  pasted text; IDs with fewer than three conversations give fewer, hence 264 rather than 300),
  labeled by three large models: Claude Opus 5.5, GPT-6 Astra and Gemini 4 Neon. A
  conversation's reference answer is the one all three give; conversations where they disagree are
  left out of scoring.
- **Labeler for the full pool:** the majority answer of three small models, Claude Sonnet 5.5,
  GPT-6 Luna and Gemini 4 Hydrogen, each run through its command-line tool on batches of 25
  conversations.
- **Definitions settled on disagreements.** After a first round, I read the large models'
  disagreements; most came from eight gaps in the definitions, not from misreading. I ruled on
  each (for example: no purpose clue means UNCLEAR, not PERSONAL; a textbook problem
  typed out by hand is PASTED; one's own draft brought to be edited is OWN_WITH_PASTE), the rulings
  went into the instructions, and every model labeled the sample again. With the rulings, the large
  models' agreement rose from 233 to 248 of 264 conversations for source and from 211 to 226 for
  use. That was measured on a shorter view of each conversation than the one used for the pool
  (see "How much of each conversation the labelers see"); all six models then labeled the sample
  again in the pool's view, where the large models agree on 239 for source and 222 for use.

### Scores on the check sample

Agreement with the reference, in the view used for the pool, on the conversations where the three
large models agree (239 for source, 222 for use):

| Labeler | Source | Use |
|---|---|---|
| Small-model majority (Sonnet 5.5, Luna, Hydrogen) | 97.1% | 95.0% |
| Gemini 4 Hydrogen alone | 98.7% | 96.8% |
| GPT-6 Luna alone | 94.1% | 89.6% |
| Claude Sonnet 5.5 alone | 89.1% | 86.0% |

These scores leave out the 25 (source) and 42 (use) conversations where the large models disagree,
which are the hardest, so they somewhat overstate accuracy on the pool. The 20 stress-test IDs
pull the other way: they make the sample harder on source than the pool as a whole. Most of Sonnet's misses go against two of
the rulings: it calls pasted material with a few of the person's own follow-ups PASTED rather than
OWN_WITH_PASTE, and it calls requests with no clue to their purpose PERSONAL rather than UNCLEAR.
In the shorter view Sonnet scored 98.0% and 95.6%; I have not found why the longer view lowers its
scores. The majority was chosen on the earlier scores, where it matched or beat every single
model. In the pool's view Hydrogen alone scores 1 to 2 points higher, a difference of a few
conversations; the majority keeps any one model's errors from carrying every label, and Hydrogen
breaks every tie (below).

The use label matters most on OWN conversations, since persona sources are built from those. On
them the majority matches the reference on 92.2% of 102 conversations, lower than across all
conversations (Sonnet alone: 81.4%). On OWN_WITH_PASTE conversations it matches 97.1% of 68.

### Alternatives I compared

On the first version of the definitions, in the shorter view:

| Labeler | Source | Use |
|---|---|---|
| Small-model majority (then Claude Haiku 5.5, Luna, Hydrogen) | 96.5% | 94.7% |
| Google Decisions API (gemini-decision-1) | 92.7% | 81.0% |
| Google Decisions API where its confidence is 0.8 or more, small models otherwise | 96.6% | 93.4% |

The Decisions API returns calibrated probabilities and costs about $2 for the whole pool. Its
errors cluster: it often labels OWN_WITH_PASTE as OWN, and it overuses UNCLEAR for use. Its confidence tracks correctness (at 0.9 or more it agreed with the reference
every time; below 0.6, about half the time). It received shorter definitions than the
command-line models, which may handicap it. Routing its low-confidence cases to the small models
did not beat the small models alone and still needed them for 73% of conversations, so the first
release uses the small-model majority.

### How much of each conversation the labelers see

The labelers see each conversation's user messages: all of them up to 12, otherwise the first 6 and
the last 6 (2.4% of pool conversations have more than 12), each message cut to its first 300 and
last 200 characters. That shows 62.7% of pool conversations whole. Keeping each message's ending
matters because people often paste material first and write their request after it.

This view replaced a shorter one after a test. The first run showed only the first 6 messages, each
cut at 400 characters, limits that were not checked against the data beforehand. On 200 random
conversations that the shorter view cut, GPT-6 Luna's source label changed on 16.5% when it saw a
long view (every message, each cut to its first 1,500 and last 500 characters), against 4% when it
simply labeled the same shorter view twice; most changes were from PASTED to OWN_WITH_PASTE, where
the request came after the paste. The view now used matched the long-view labels on 93.5%
of conversations for source and 89.5% for use, close to Luna's own run-to-run agreement (96% and
90%). The long view's inputs are about three times larger, too costly for three models over the
whole pool. The pool was relabeled in the new view; conversations that both views show
whole kept their first-run labels.

### Running it

The small models ran on ordinary subscriptions, so the labels cost no API fees. For the 18,769
conversations that both views show whole, the labels each model had already made in the first run
were kept (Sonnet 5,158, Luna 7,596, Hydrogen 1,820). The first run used the same three models and
the definitions with the eight rulings; the current instructions differ only in the paragraph
describing the view. Everything else was labeled in the pool's view, in batches of up to 25
conversations and 25,000 characters: Sonnet 28,345 conversations in 1,142 batches, Luna 25,907 in
1,052. To save quota, Hydrogen labeled only the conversations where Sonnet and Luna disagreed or one
gave no answer, 9,576 of them; that gives exactly the three-way majority.

Claude Sonnet 5.5's safeguards stopped 43 of its 1,142 batches, apparently on jailbreak role-play
and security-related messages. When I reran those conversations in batches of 5, 41 of 215 batches
were stopped again, leaving 207 conversations with no Sonnet answer, decided by Luna and Hydrogen
alone; 23 of them have no majority on source and 29 on use. These conversations are likely
overrepresented in adversarial material. Overall, no two models agree on the source of 349
conversations (1.0%) and on the use of 230 (0.7%); these are released as NO_MAJORITY. A model's
missing answer is an empty cell, so the 207 can be found by their empty Sonnet columns.

## Results on the pool

### Source and use of the pool's conversations

| Source | Conversations | | Use | Conversations |
|---|---|---|---|---|
| OWN | 16,695 (49.8%) | | UNCLEAR | 14,202 (42.4%) |
| OWN_WITH_PASTE | 11,094 (33.1%) | | PERSONAL | 7,469 (22.3%) |
| PASTED | 4,056 (12.1%) | | STUDY | 6,487 (19.4%) |
| TEMPLATE | 1,001 (3.0%) | | WORK | 4,388 (13.1%) |
| NO_MAJORITY | 349 (1.0%) | | JOB_SEARCH | 727 (2.2%) |
| UNCLEAR | 308 (0.9%) | | NO_MAJORITY | 230 (0.7%) |

Counts are of the 33,503 rows: 33,492 conversations, 11 of which were sent by more than one ID. Half of the pool's conversations are the
person's own writing throughout, and another third are their own words around material they
brought.

Use is UNCLEAR for 42% of conversations because the definitions require a clue to the purpose.
Among the 19,071 conversations with a clear use, 39.2% are personal, 34.0% study, 23.0% work and
3.8% job search. This is not comparable with a classifier that assigns every conversation a
purpose: Ma et al. (arXiv:2609.28990) classified 51% of a US WildChat-4.8M sample as work, with no
UNCLEAR answer.

Source and use are related. Study conversations are mostly pasted (3,332 of 6,487) or own words
around pasted material (2,389); only 667 are the person's own writing throughout. Among own-writing
conversations with a clear use, 67.7% are personal, 20.8% work, 7.8% study and 3.7% job search.
Work in this pool is largely small businesses and side ventures (online shop listings, social
media accounts, business plans), with some office work; that is from reading the conversations of
12 users, not a count.

### Persona sources

A persona needs enough of one person's own writing to describe a style. I measure it only on
conversations labeled OWN, because pasted material, even around the person's own words, would
swamp the style numbers. 632 of the 2,919 IDs have no OWN conversation at all. The cost is that
people who mostly bring material to work on drop out, which matters most for work: counting
OWN_WITH_PASTE conversations too, 336 IDs would have at least 10 work messages in at least 2
conversations, against 136 below. The conversation labels allow either choice.

Persona sources are counted separately for each use, because people write somewhat differently at
work (below). An ID is a source for a use when it has at least 10 messages across at least 2 OWN
conversations of that use:

| Use | Persona sources |
|---|---|
| Personal | 469 |
| Work | 136 |
| Study | 58 |
| Job search | 15 |

That is 644 distinct IDs; 33 are sources for two or more uses. The 10-message floor was set before
seeing these counts, to match the pool's floor; at 5 messages the work count roughly doubles. Above
the floor, a work source has a median of 15 own messages in 5 conversations (largest 73), and a
personal source 17 in 6 (largest 132): enough for examples in a prompt, thin for fine-tuning on
one person.

Most IDs use the chatbot for one thing. Of the 1,189 IDs with at least 5 conversations of clear
use, the largest single use covers all of them for 600, more than 90% but not all for 83, more
than 70% up to 90% for 299, more than 50% up to 70% for 155, and half or less for 52. Because an ID
is a network address, a person who uses the chatbot at work and at home may appear as two IDs,
which would make single use look more common than it is.

### Is one user's style consistent?

If a user's own writing has a recognizable style, two random halves of their conversations should
look more like each other than like other users' writing. For the 1,174 IDs with at least 10 own
messages whose OWN conversations (of any use) fall in both halves, I split each ID's OWN
conversations at random into two halves (so the messages of one conversation stay together) and
described each half by four simple style numbers: message length (on a log scale), share starting
lowercase, share ending with a period, question mark or exclamation mark, and share containing a
question mark. Nearness is Euclidean distance on the four numbers, each standardized. Over 20
random splits:

- An ID's own other half was the nearest of all 1,174 in 3.2% of cases; chance is 0.09%.
- For the median ID, 6.3% of other IDs' halves were nearer than its own second half; chance is 50%.

So style is fairly stable across a user's conversations even on these crude measures. A first
version split messages rather than conversations; that partly measures how alike the messages of
one conversation are, so I replaced it before reporting.

### Do people write differently at work?

Few users have enough own writing in both uses: 115 have at least 3 own messages in work and in
personal conversations. Results on them:

- **Length.** Work messages are longer for 72 users and shorter for 43 (sign test p = 0.009); for
  the median user, 18% longer.
- **Formality markers.** Messages look slightly more formal at work, but none of the differences is
  statistically clear at this sample size. Percentages are averages of each user's share; users
  with the same share in both uses (often zero) are left out of the higher/lower counts.

| Share of messages with | Work | Personal | Users higher at work / lower |
|---|---|---|---|
| A bare command start ("write…", "give me…") | 24.6% | 17.3% | 53 / 35 (p = 0.07) |
| A contraction ("don't", "I'm") | 10.8% | 14.4% | 32 / 48 (p = 0.09) |
| Casual spelling ("u", "pls", "lol", "ok") | 1.7% | 2.8% | 8 / 16 (p = 0.15) |
| Please | 5.1% | 4.0% | 24 / 21 |
| Thanks | 2.4% | 2.8% | 13 / 14 |
| A greeting | 2.3% | 1.9% | 9 / 9 |

- **Matching.** For the 60 users with at least 3 own work messages and at least 2 personal
  conversations (6 or more messages), I split the personal conversations into halves at random (50
  splits; a split that leaves a user with an empty half drops that user for that split) and asked
  what share of other users' personal halves are nearer to the user's own half. On the four style
  numbers (Euclidean distance, standardized), querying with the user's work writing gives 11.3%,
  against 7.3% with their other personal half (chance is 50%). On word choice, measured by the
  relative frequencies of 60 common function words (cosine distance; a standard style measure
  little affected by topic), work writing gives 28.8%, against 13.7% for personal writing.

So a user's quirks carry across uses (reading their messages, a user who writes "l" for "I" or
opens with "Good morning" does so in both), but word choice at work differs noticeably. Function
words partly follow the kind of request, so this mixes how people write with what they ask for at
work; a simulated work user needs both. This is why persona sources are counted per use.

## Detecting pasted text

Separating a person's own words from what they paste matters for any use of chat logs as a model
of how people write. I tried simple signals first. On the 50 labeled IDs, message length, the
share of messages addressing the assistant ("I", "you", "please", "can you") and repetition within
an ID do not separate pasted from own writing: terse users who write their own short questions
look like users pasting short quiz questions. A cross-user signal is precise but misses most
pasting. The share of an ID's messages whose normalized text (lowercase letters only, 30+
characters) another ID also sent anywhere in WildChat-4.8M is zero for all 27 IDs that at least two
labelers called own writing, but catches only some of the pasting IDs (40%, 8% and 0% of messages
for the three pasting IDs I checked).

A search of published work on chatbot logs and LLM evaluation found no validated method for
own-versus-pasted text in chatbot logs, no labeled dataset for it, and no study that checks such a
method against human judgment. Text-reuse and plagiarism detection, which match text against known
sources, is a different problem.
The model-labeled check sample and the instructions
released here are a starting point; whether a trained classifier would generalize beyond
WildChat-4.8M is an open question.

## What is released

- **Code** to download WildChat-4.8M, clean it, build the pool, label it and score the labelers.
- **`release/pool_conversation_labels.csv`**, one row per pool conversation (33,503 rows):
  `conv_id`, `hashed_ip`, `conversation_hash`, each small model's answers (`sonnet_source`,
  `sonnet_use`, `luna_…`, `hydrogen_…`; empty where the model gave none) and the majority answers
  `source` and `use` (NO_MAJORITY where no two agree).
- **`release/pool_id_summary.csv`**, one row per ID (2,919): conversation counts by source
  (`source_own` …) and use (`use_work` …), use shares, own-message counts per use
  (`own_msgs_work`, `own_convs_work` …), the four style numbers on own writing, and
  `persona_work`, `persona_personal`, `persona_study`, `persona_job_search` (true when the ID is a
  persona source for that use).
- **`release/check_sample_labels.csv`**: all six models' answers for the 264 conversations in all
  three labeling rounds (columns without a prefix are the current round; `v2_` and `v1_` the
  earlier ones), with the reference answers.
- **`release/id_check_labels.csv`**: the three large models' answers for the 50-ID template check.

All tables are CSV. To get the text, join on `hashed_ip` and `conversation_hash` to WildChat-4.8M.
WildChat-4.8M can hold several rows for one pair (resubmissions) and messages that cleaning
removed, so to see exactly the messages that were labeled, run `build_user_messages.py` and
`clean.py` and join to their output, `data/derived/clean_messages.parquet`.
- **The labeling instructions**, all three versions (the first definitions; the definitions with the
  eight rulings; the same with the description of the pool's view), and the rulings.

Not released: message text (it is in WildChat-4.8M, and the keys join back to it), the models'
one-line reasons for each label (they paraphrase users' messages and can repeat personal details),
and any model-written description of a user.

## Limits

- `hashed_ip` is a network address, not a person: one person can appear under several addresses,
  and one address can carry several people. The pool's band of 10 to 199 messages and the check
  above make shared addresses rare, not absent.
- Labels are judged from at most 12 messages per conversation (the first and last 6), each cut to
  its first 300 and last 200 characters.
- On the conversations persona sources are built from (the person's own writing), the use label
  matches the reference 92% of the time, so a few of a work persona's conversations are not work.
- Style is measured on OWN conversations only, so users who mostly bring material to work on are
  underrepresented among persona sources. The work-versus-personal comparison rests on 115
  users, and formality and word choice were measured with simple word lists.
- The reference is agreement among large models, not human judgment. The small labelers come from
  the same three model families as the large reference models, so an error shared within a family
  would not show up as disagreement. I settled the definitions with my own rulings on
  disagreements.
- Only exact duplicates are removed. Near-duplicates (a template with one word changed) are caught
  only partly, by the template-share rule.
- Thresholds (30 characters, two IDs, the 10 to 199 band, the 0.5 template share) were set from
  the data and from reading samples. The template-share cut was checked on 50 labeled IDs; the
  others were not tuned against a labeled set.
- Country comes from the network address, so VPN users are counted where their VPN exits.
- The data covers users of a free ChatGPT interface from April 2023 to July 2025, who differ from
  the users of any particular assistant today.

## Reproducing

All data steps run with DuckDB on a laptop against the downloaded Parquet files; labeling needs the
command-line tools of the three model providers.

| Script | What it does |
|---|---|
| `download_wildchat.sh` | Downloads the 86 files with resume and size checks |
| `inventory.py` | Row counts, schema, dates, models |
| `build_user_messages.py` | One row per user message in English conversations, with conversation metadata |
| `explore_user_messages.py` | Role order, length distribution, exact repeats, fake-history count |
| `check_hash_duplicates.py` | Rows sharing a `conversation_hash` |
| `clean.py` | Rules R1 to R4 and per-ID template share |
| `build_conv_sample.py` | The 264-conversation check sample and the per-ID shared-text share |
| `build_pool_batches.py` | Every pool conversation in the first, shorter view (first run only) |
| `build_view_test.py`, `compare_view_test.py` | The test of how much of each conversation to show |
| `build_pool_v3.py`, `build_conv_sample_v3.py` | The pool and the check sample in the pool's view |
| `label_pool.py`, `pool_tiebreak.py` | Labeling with the small models, the tie-break and the merge |
| `build_id_tables.py` | Per-ID tables, persona sources and the consistency test |
| `work_personal_style.py`, `work_personal_formality.py` | Work versus personal writing of the same users |
| `compare_conv_labels.py` | Scores labelers against the large-model reference |
| `label_decisions.py` | The Decisions API comparison |

## License and citation

The code is released under the MIT license and the labels under ODC-BY, matching WildChat-4.8M.
If you use the labels, please also cite the WildChat paper: Zhao, Ren, Hessel, Cardie, Choi and
Deng, "WildChat: 1M ChatGPT Interaction Logs in the Wild", ICLR 2024. Removal requests made to WildChat's authors apply here
too: a conversation removed from WildChat-4.8M will be removed from these labels.
