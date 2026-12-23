# Interview practice: the questions

`practice.py` reads this file. Under a topic comes a question with its level, under the question what a good answer contains:
what to say, then after `|` the words that show it was said (any one of them, a word may be cut short). `#number` wants a
number, `#i` more "I" than "we", `#short` an answer under two minutes. Your own questions go in `shani/data/practice.md`,
written the same way; that file stays on the laptop.

## llm

### What is a token, and why does it matter? (easy)
- a piece of a word, not always a whole word | piece, part of a word, subword, sub word, bpe, characters
- price and limits are counted in tokens | price, cost, pricing, limit, bill, charge
- the context window is a number of tokens | context window, context length, context size
- Hindi and code need more tokens than plain English | hindi, language, code, json

### What are embeddings, and what do you use them for? (easy)
- a list of numbers that stands for the meaning | numbers, vector, numeric
- texts with a similar meaning lie close together | similar, close, near, distance
- compared with cosine similarity or the dot product | cosine, dot product
- used for search, RAG, clustering, duplicates | search, retriev, rag, cluster, duplicate, recommend
- question and documents need the same model | same model, same embedding

### How does attention work, in simple words? (medium)
- every token looks at the other tokens | every token, each token, other tokens, each word, every word, other words
- with query, key and value | query, key
- scores become weights through softmax | softmax, weight, score
- several heads look for different things | head
- the cost grows with the square of the length | square, quadratic, n squared

### What does temperature do, and when do you set it low? (easy)
- how random the choice of the next token is | random, probab, distribution, sampling
- low for extraction, code and JSON | extract, code, json, determin, consistent, classif
- higher for ideas and creative text | creativ, ideas, brainstorm, variety, diverse
- low does not mean correct | not mean, not correct, still wrong, still be wrong, hallucinat, not guarantee

### How do you choose between prompting, RAG and fine-tuning? (medium)
- prompting first, it is the cheapest | start with prompt, prompting first, prompt first, cheap, simplest, start with
- RAG when the knowledge is private or changes | private, fresh, chang, up to date, latest, own data, own documents
- fine-tuning for a style, a format or a narrow skill | style, format, tone, behav, narrow, skill
- fine-tuning needs data and has to be repeated | examples, retrain, expens, labelled, labeled, training data
- compare them on an eval set | eval, measure, test set, benchmark

### Why do models hallucinate, and what do you do about it? (medium)
- they predict likely text and look nothing up | predict, likely, probab, next token, next word
- ground the answer in sources you fetched | ground, rag, retriev, source
- let the model say that it doesn't know | don't know, do not know, not sure, refuse, abstain, i don't
- ask for citations and check them | citation, cite, reference, quote
- measure it on a fixed set | eval, measure, test set, faithful

### What is quantization? (medium)
- weights are stored with fewer bits, such as int8 | bits, int8, int4, int 8, int 4, 8 bit, 4 bit, precision, fp16
- the model needs less memory | memory, ram, vram, smaller
- and runs faster | fast, speed, latency, throughput
- some quality is lost, so test it | accuracy, quality, loss, test

### How do you get reliable JSON out of a model? (medium)
- structured output or tool calling with a schema | structured output, tool call, function call, schema, json mode
- validate it, for example with Pydantic | validat, pydantic, parse, zod
- send the error back and try again, a few times at most | retry, again, repair, error
- low temperature and few, clearly named fields | temperature, few fields, field names, clear names, example
- have a fallback and log the failures | fallback, log, default

## rag

### Explain how RAG works, from the document to the answer. (easy)
- split the documents into chunks | chunk, split
- embed the chunks and store the vectors | embed, vector
- fetch the chunks closest to the question | top k, retriev, closest, similar, nearest, search
- put them in the prompt and answer only from them | prompt, augment, ground, context
- show the sources | citation, cite, source, reference

### How do you choose the chunk size for RAG? (medium)
- small chunks match well but lose context | small, lose, precise
- big chunks bring noise and cost tokens | big, large, noise, cost
- cut at headings and paragraphs, with some overlap | overlap, heading, paragraph, section, semantic, structure
- try a few sizes on an eval set | eval, test, measure, experiment, recall

### A RAG answer is wrong although the right document exists, how do you debug it? (hard)
- see which chunks came back, with ids and scores | which chunks, retrieved, ids, scores, log, trace
- was the document indexed at all, or filtered out | index, filter, ingest, permission, stale
- it ranks too low: hybrid search or a reranker | rank, hybrid, bm25, keyword
- it was in the prompt and the model ignored it | ignored, lost in the middle, in the prompt, instruction, order
- change one thing and run the eval set again | one thing, one change, one at a time, eval, regression

### What is hybrid search, and what does a reranker do? (medium)
- keyword search together with vector search | keyword, bm25, full text, sparse, lexical
- keywords catch names, codes and rare words | names, codes, exact, ids, rare, acronym
- the two lists are merged, for example with rank fusion | merge, combin, fusion, rrf, weighted
- a reranker reads question and chunk together and sorts again | rerank, re rank, cross encoder, sort again, reorder
- it costs time, so only for the top results | latency, slow, top 50, top 20, top results, cost

### How do you evaluate a RAG system? (hard)
- a set of real questions with known answers | golden, test set, eval set, ground truth, real questions, dataset
- retrieval alone: recall at k, MRR | recall, mrr, hit rate, ndcg
- the answer alone: faithful to the sources, and relevant | faithful, grounded, relevan, correct
- a model as judge, checked against people | judge, human, people, manual
- run it on every change | every change, regression, ci, before release, each release, every release

### How do you keep a RAG index up to date? (medium)
- notice changed documents by hash or timestamp | hash, timestamp, changed, webhook, modified
- embed only those chunks again | only, incremental, re embed, upsert
- delete what was removed | delete, remove, stale
- keep source, date and version with each chunk | metadata, version, date
- a new embedding model means doing everything again | new model, embedding model, everything again, reindex, re index

### How do you keep users from seeing documents they may not see in a RAG app? (hard)
- store with every chunk who may see it | metadata, permission, acl, access, role, tenant
- filter in the search itself, before the model sees it | filter, before, at retrieval, row level
- never leave that to the prompt | prompt, instruction, not rely
- keep caches apart for each user | cache, per user
- test it with a user who has no access | test, audit, log

## agents

### What is the difference between an agent and a fixed workflow? (medium)
- in a workflow the code decides the steps | code decides, fixed, predefined, determin, hard coded, hardcoded
- in an agent the model picks the next step and the tool | model decides, decides, picks, chooses, dynamic, autonom
- workflows are cheaper, faster and easier to test | cheap, test, predictable, debug, reliab
- an agent when the way can't be known before | unknown, open ended, unpredictable, flexible, depends, not known
- start with the simple one | start simple, simplest, start with, only when

### How does tool calling work? (easy)
- you describe the tools: name, purpose, schema | describ, schema, name, parameters
- the model answers with a tool name and arguments | arguments, json, returns
- your code runs the tool, the model doesn't | your code, my code, our code, application, we run, execute, backend
- the result goes back to the model for the final answer | result, back to the model, final
- check the arguments and the permission first | validat, permission, check, safe, confirm

### What is MCP, and why was it made? (medium)
- a standard way to connect models with tools and data | standard, protocol, connect
- a server offers tools, resources and prompts | resources, prompts, server
- the client is the app, such as Claude or an IDE | client, host, ide, cursor
- one server works in many apps | once, reuse, many apps, every app, any client, any app
- a foreign server is untrusted | trust, secur, permission, inject

### How do you stop an agent from running forever or spending too much? (medium)
- a limit on the steps | max steps, limit, iterations, maximum
- a budget for tokens, money and time | budget, token, cost, timeout, time limit
- notice the same call again and again | same call, loop, repeat, duplicate
- a clear end condition | stop condition, stopping, done, goal, finish, end condition
- hand over to a person | human, person, escalat, approv

### What is prompt injection, and how do you defend against it? (hard)
- text from outside gives the model orders | instruction, order, command, web page, email, untrusted, malicious
- a better prompt alone doesn't stop it | prompt alone, not enough, cannot rely, can't rely, no prompt
- give the tools as few rights as possible | least privilege, permission, limited, scope, read only
- a person approves risky actions | approv, confirm, human
- keep outside text apart and watch what goes out | separate, isolat, filter, sandbox, exfiltrat, output

### How do you give an agent memory? (medium)
- short term: the conversation in the context window | context window, short term, conversation, history
- sum it up when it gets long | summar, compress, compact, trim
- long term: facts in a database, fetched when needed | database, long term, store, vector, retriev
- decide what is worth keeping, and let the user delete it | decide, delete, what to store, relevan, privacy

### When do you use several agents instead of one? (hard)
- parts of the work can run side by side | parallel, side by side, same time, concurrent
- each has its own context and tools | own context, separate context, special, own tools
- it costs more tokens and is harder to debug | token, cost, latency, debug, complex
- try one agent with good tools first | one agent, single agent, start with

## evals

### How do you test an LLM feature that has no single right answer? (medium)
- write down what good means, as a rubric | rubric, criteria, define
- collect real examples, the hard ones too | real, examples, edge case, dataset, production
- let code check what code can check | code, format, length, regex, determin, assert, rule
- a model as judge for the rest, compared with people | judge, human, people, label
- compare versions on the same set | compare, version, same set, baseline, regression

### Can you trust an LLM as a judge? (hard)
- only after comparing it with people | human, people, label, agreement, calibrat
- it likes long answers and the first option | long, verbos, position, first option, order, bias
- it may prefer text of its own model | own, same model, self
- a clear rubric, one question at a time | rubric, one at a time, specific, binary, yes or no, scale
- shuffle the order and ask for a reason | shuffle, swap, random, reason, explain

### You change the prompt or the model, how do you know nothing got worse? (medium)
- a fixed eval set runs before the release | eval, test set, fixed, regression
- prompt, model and settings have versions | version, git, pin, track
- look at the cases that flipped, not only the average | flipped, which cases, individual, diff, per case, average
- a few users get it first | canary, a b test, ab test, few users, percent, gradual, shadow
- there is a way back | roll back, rollback, revert, go back

### What do you log for an LLM app in production? (medium)
- prompt, answer, model and version | prompt, input, output, response, version
- tokens, cost and time of every step | token, cost, latency
- tool calls and retrieved chunks | tool, retriev, chunk, trace, span
- what the users did with it | feedback, thumbs, edit, retry, rating
- no personal data, or only masked | personal, pii, mask, redact, privacy

## production

### An LLM feature is too slow, what do you do? (medium)
- measure where the time goes | measure, profil, trace, where the time, breakdown
- stream the answer | stream
- a smaller model, a shorter prompt, a shorter answer | smaller, shorter, fewer tokens, less token, reduce
- cache, also the start of the prompt | cach
- do things side by side | parallel, concurrent, async, side by side, same time

### How do you cut the cost of an LLM app? (medium)
- know the cost per request or per solved task | per request, per task, per user, measure, track
- easy work goes to a small model | small model, smaller model, cheaper model, rout
- prompt caching and a shorter context | cach, shorter, trim, fewer
- batch what is not urgent | batch, offline, not urgent
- check the quality afterwards | eval, quality, test

### The model API fails or times out, what does your code do? (medium)
- a timeout on every call | timeout, time out
- retry with exponential backoff and jitter | retry, retries, backoff, exponential, jitter
- only for errors that pass, such as 429 and 5xx | 429, 5xx, 500, 503, rate limit, transient, temporary
- a second model or provider | fallback, second, another model, another provider, other provider
- tell the user honestly, or queue it | user, message, degrade, queue, graceful

### What is streaming, and how do you build it? (medium)
- tokens are sent as they are made | as they, token by token, word by word, generated, chunk
- server-sent events or a websocket | sse, server sent, websocket, web socket, event stream
- the first word comes sooner, the total stays the same | first token, first word, perceived, feel, ttft, total
- handle an error or a stop in the middle | error, cancel, stop, disconnect, abort, middle
- no proxy may hold it back | buffer, nginx, proxy

### Users complain about bad answers after a model update, what now? (hard)
- go back to the old version first | roll back, rollback, revert, previous, old version, pin
- read the traces of the bad answers | trace, log, example, look at
- find the pattern and reproduce it | reproduc, pattern, categor, cluster
- put those cases into the eval set | eval, test
- release again in small steps | canary, gradual, small, percent, staged

## python

### What is the GIL, and when does it matter? (medium)
- only one thread runs Python code at a time | one thread, single thread, at a time, lock
- threads still help while waiting for the network | i o, io bound, network, waiting, api
- heavy computing needs processes or C code | process, multiprocess, cpu, numpy, c extension
- there is a build without it since 3.13 | 3.13, free threaded, no gil, nogil, without the gil, without gil

### What does async give you in a FastAPI backend? (medium)
- one thread serves many waiting requests | many, concurren, event loop, waiting
- for the network, the database and other APIs | i o, io bound, database, api, network
- a blocking call stops all the others | block, freeze, stops, sync
- blocking work goes into a thread pool or a plain def | thread pool, threadpool, normal def, plain def, run in, executor, worker
- it makes no computing faster | cpu, compute, not faster

### When do you use a list, a tuple, a set and a dict? (easy)
- list: in order, and it can change | order, mutable, chang, append
- tuple: fixed, can be a dict key | fixed, immutable, cannot change, can't change
- set: no duplicates, quick to ask if something is in it | duplicate, unique, membership
- dict: look up by key in constant time | key, lookup, look up, constant, hash

### What is a generator in Python? (easy)
- it gives values one at a time with yield | yield, one at a time, one by one, lazy
- it remembers its place between calls | state, pause, resume, remember, where it
- it saves memory on big data | memory, large, big
- it can be read only once | once, exhaust

### What is a decorator, and where have you used one? (medium)
- a function that takes a function and returns one | takes a function, returns a function, wrap, another function
- it adds something without changing the function | before, after, without chang, extra, add
- examples: logging, cache, retry, FastAPI routes | log, timing, cache, route, auth, retry, fastapi
- functools.wraps keeps the name | functools, wraps

### A Python service uses more and more memory, how do you find out why? (hard)
- see when it grows | when, grow, graph, per request, monitor, over time
- compare two snapshots with tracemalloc or a profiler | tracemalloc, profiler, snapshot, memray, objgraph
- usual causes: global lists, caches without a limit | global, cache, connection, reference, unbounded
- reproduce it with a load test | reproduc, load test, locally
- fix it and watch it again | fix, limit, max size, maxsize, lru, watch

## backend

### What happens between a request and the answer in your FastAPI app? (medium)
- a proxy with TLS stands in front | proxy, nginx, caddy, tls, https, load balancer
- check who it is | auth, token, jwt, session, login
- validate the body with Pydantic | validat, pydantic, schema
- do the work: database, other services | database, db, service, query, logic
- answer with the right status, and log it | response, error, log, status

### How do you protect an API from too many requests? (medium)
- a limit for each user or key | per user, per key, per ip, api key, each user
- token bucket or sliding window | token bucket, sliding window, fixed window, leaky, counter
- counters in Redis when there are several servers | redis, shared, distributed
- answer 429 with Retry-After | 429, retry after, too many requests
- limit the expensive part too, such as tokens | cost, tokens, size, quota

### What does idempotent mean, and where do you need it? (medium)
- doing it twice has the same effect as doing it once | twice, same effect, same result, multiple times, once
- GET, PUT and DELETE are, POST usually isn't | put, delete, post
- needed for retries, payments and webhooks | retry, retries, payment, webhook, order
- done with a stored idempotency key | idempotency key, unique key, unique id, stored, request id

### When do you move work into a background queue? (medium)
- when it takes longer than the user should wait | slow, long, wait, seconds
- mails, PDFs, embeddings, imports | email, mail, pdf, embed, import, report, video
- the request answers at once with a job id | job id, 202, immediately, at once, right away
- failed jobs are tried again, then put aside | retry, retries, dead letter, fail
- a job must be safe to run twice | twice, idempot, duplicate

### How do you keep API keys and other secrets safe? (easy)
- never in the code or in git | git, commit, hard code, hardcode, repo
- environment variables or a secret manager | environment, env, vault, secret manager, secrets manager
- never in the browser | browser, frontend, front end, client side, server side
- few rights for each key, and change them | rotat, scope, least, limited, separate
- a leaked key is revoked first | revoke, leak, disable

## database

### What does a database index do, and what does it cost? (easy)
- it finds rows without reading the whole table | full scan, whole table, entire table, faster, b tree, btree
- for columns in where, join and order by | where, join, order by, filter, sort
- writes get slower and it takes space | write, insert, slower, space, storage, disk
- look at the plan with explain | explain, query plan, analyze, analyse

### What is the N plus one query problem? (medium)
- one query for the list, then one more for every row | every row, each row, each item, loop, for every, for each
- it hurts only with many rows | many, grows, slow, large, production
- fix it with a join or one query for all | join, in clause, one query, single query, where in
- or eager loading in the ORM | eager, orm, prefetch, select related, joinedload
- the query log shows it | log, monitor, count, trace

### What is a transaction, and when do you need one? (medium)
- several changes happen together or not at all | all or nothing, all or none, atomic, together, none
- for example money from one account to another | money, account, transfer, order, stock, bank
- commit or roll back | commit, rollback, roll back
- isolation: what others see meanwhile | isolation, concurrent, others, dirty, lock
- keep it short, with no API call inside | short, api call, long

### Do you need a vector database, or is Postgres enough? (medium)
- pgvector puts vectors into Postgres | pgvector, pg vector
- that is enough for some millions of vectors | million, small, medium, enough
- one system, with filters and joins on your own data | one system, join, filter, same database, simple
- a special one for very many vectors or a heavy load | billion, very large, pinecone, qdrant, milvus, weaviate, throughput
- HNSW gives up some recall for speed | hnsw, approximate, ivf, recall

### Do you pick SQL or NoSQL for a new product? (medium)
- SQL by default: relations, transactions, a schema | relation, transaction, schema, default, join
- NoSQL for loose documents or a very high write load | flexible, document, write, key value, scale, unstructured
- Postgres can keep JSON as well | json
- decide by how the data will be read | access pattern, how the data, quer, read

## ml

### What is overfitting, and how do you notice and fix it? (easy)
- good on the training data, bad on new data | new data, unseen, generali, memoris, memoriz
- the gap between training and validation shows it | validation, gap, curve
- more data or augmentation | more data, augment
- a simpler model, regularisation, dropout | regulari, dropout, simpler, l1, l2, weight decay
- early stopping or cross validation | early stop, cross valid

### Explain precision and recall with an example. (easy)
- precision: how many of the found ones are right | precision
- recall: how many of the right ones were found | recall
- one goes up and the other down, the threshold decides | threshold, trade, other goes, balance
- cancer or fraud needs recall, a spam filter precision | cancer, disease, fraud, spam, medical
- F1 puts both into one number | f1, f one, harmonic

### What is data leakage in machine learning? (medium)
- training sees something that won't be there later | future, not available, won't be, test data, information
- for example scaling before the split, or one person in both sets | scal, same user, same person, duplicate, normali
- the sign: results too good to be true | too good, suspicious, unrealistic, very high
- split first, by time or by person | split first, before, by time, time based, group, pipeline

### One class has 99 percent of your data, what do you do? (medium)
- accuracy says nothing here | accuracy, misleading
- look at precision, recall and the PR curve | precision, recall, f1, pr curve, auc
- class weights or resampling | weight, oversampl, undersampl, smote, resampl
- set the threshold by what a mistake costs | threshold, cost
- collect more of the rare class | collect, more data, rare, anomaly

### What changes when a model goes from a notebook into production? (medium)
- an API with validation and versions | api, endpoint, validat, version, serv
- the data is prepared the same way in both | preprocess, pipeline, skew, feature
- watch latency, errors and drift | monitor, drift, latency
- tests, and a way back | test, rollback, roll back, ci
- train it again from time to time | retrain, train again

## design

### Design a support chatbot over a company's documents. (hard)
- ask first: users, documents, languages, what is good | how many, requirement, ask, scale, clarif
- bring the documents in: parse, chunk, embed, keep fresh | ingest, parse, chunk, embed, index
- answer: retrieve, rerank, prompt, stream | retriev, rerank, prompt, stream
- access rights and personal data | permission, access, pii, privacy, auth
- evals and monitoring | eval, monitor, metric, feedback
- hand over to a person | human, escalat, handoff, hand over, ticket

### Design a pipeline that turns 100 thousand PDFs into a searchable index. (hard)
- a queue with workers | queue, worker, parallel, batch
- parse them, with OCR for scans | parse, ocr, scan, extract
- every step can run again without doubling anything | idempot, retry, hash, duplicate, resume, again
- rate limits and cost of the embedding API | rate limit, cost, batch
- a status for each document, and errors to look at | status, error, dead letter, monitor, dashboard

### Design a service that sums up long texts for many users. (hard)
- limits on size and on requests for each user | limit, quota, rate
- split long texts, sum up the parts, then the whole | split, chunk, map reduce, parts, hierarch
- a queue for long ones, streaming for short ones | queue, async, stream, background
- the same text comes from a cache | cach, hash, same text
- watch cost, time and quality | cost, latency, quality, monitor, eval

### How would you build a voice assistant that answers within a second? (hard)
- three stages: speech to text, model, text to speech | speech to text, stt, text to speech, tts, whisper
- stream every stage into the next | stream, partial, sentence by sentence, chunk
- know when the user has finished | silence, vad, voice activity, end of, turn, pause, finished
- let them interrupt | interrupt, barge, cut
- measure the time of each stage | latency, measure, budget, millisecond, each stage

### Design a URL shortener. (medium)
- far more reads than writes | read, redirect
- a short unique id, such as base62 of a counter | base62, base 62, counter, random, hash, collision, unique
- a table from id to URL | table, database, key value, map
- the popular ones come from a cache | cach, redis, cdn
- expiry, abuse and click counts | expir, abuse, spam, analytics, click, rate

## dsa

### How does a hash map work, and what can go wrong? (easy)
- a hash function turns the key into a place | hash function, bucket, index, slot
- look up, insert and delete in constant time on average | constant, o 1, o of 1, average
- two keys in one place: chaining or open addressing | collision, chain, linked list, open address, probing
- it grows and is rebuilt when it fills up | resize, rehash, grow, load factor
- the worst case is linear | worst, linear, o n, o of n

### When do you use BFS and when DFS? (easy)
- BFS goes level by level with a queue | level, queue
- DFS goes deep with a stack or recursion | stack, recurs, deep
- BFS finds the shortest path without weights | shortest, unweighted, fewest
- DFS for cycles, all paths, topological order | cycle, all paths, topolog, connected, backtrack
- mark what you have visited | visited, seen, mark

### What is the two pointers technique? (easy)
- two positions move through a sorted array or a string | left, right, sorted, start and end, both ends
- one pass instead of a loop in a loop | linear, o n, o of n, quadratic, nested, single pass, one pass
- examples: a pair with a given sum, a palindrome | sum, palindrome, duplicate, container
- the sliding window is a relative | sliding window, window

### Explain Big O with two examples from your own work. (easy)
- how time or memory grows with the input | grow, input, size, scale
- only the biggest term counts | biggest, dominant, constant factor, ignore
- a dict lookup is constant, a loop in a loop quadratic | quadratic, n log n, linear, nested, lookup, binary search
- memory counts too | memory, space

### How do you find the top ten words in a huge text? (medium)
- count them with a hash map | count, hash map, dict, dictionary
- keep a heap of ten | heap, priority queue
- that is n log k instead of sorting everything | n log k, sort, log
- too big for memory: split, count the parts, merge | split, partition, map reduce, merge, stream, chunk

## behavioral

### Tell me about yourself. (easy)
- who you are now, in one sentence | i am, i'm, currently, working as, engineer
- one thing you built, with a number | #number
- why this role | role, because, looking for, interested, want to, position
- all of it in under two minutes | #short

### Tell me about a hard bug you solved. (medium)
- where it was and who it hurt | client, production, users, project, customer
- what you did yourself | #i
- how you found the cause | found, cause, log, reproduc, trace, debug
- the result, with a number | #number
- what you do differently since then | since, learn, now i, next time, after that

### Tell me about a time you were wrong. (medium)
- a real mistake | mistake, wrong, failed, broke, missed
- what it caused | caused, because of, impact, lost, delay, went down, had to
- how you noticed it and told people | told, noticed, realis, realiz, inform
- what you changed afterwards | changed, since, learn, added, now i, process

### A teammate disagrees with your design, what do you do? (medium)
- find out why first | understand, listen, ask, their reason, their point
- compare with facts, such as a small test | test, data, number, measure, prototype, benchmark
- decide together and write it down | decide, document, wrote, write
- support the decision even if it isn't yours | support, commit, even if, accept, respect
- an example from real work | example, once, when i, we had

### Why do you want to work here? (easy)
- something true about their product | product, your company, users, customers
- what you have done that fits | i have, i built, my experience, worked on
- what you want to take on | learn, grow, own, take on
- short | #short

### You have two deadlines on the same day, what do you do? (easy)
- find out which one matters more, and to whom | priorit, impact, important, urgent
- tell people early | tell, early, communicat, inform, manager, let them know
- cut the scope or ask for help | scope, help, smaller, mvp, delegate
- an example | example, once, when i

### Explain RAG to someone who doesn't work with computers. (medium)
- a picture from daily life, such as an open book exam | library, book, exam, imagine, like a, shop
- the model alone answers from memory and can be wrong | memory, remember, wrong, guess, make up, makes up
- it looks the answer up first, then speaks | look, search, find
- it shows where it got it | where, source, page
- why that helps them | useful, help, trust, so you

### Walk me through a project you are proud of. (medium)
- the problem, and who had it | problem, users, needed, because
- what you built yourself | #i
- one hard decision and the reason | decid, chose, instead, trade off, tradeoff
- the result, with a number | #number
- what you would do differently | differently, next time, improve, would change
