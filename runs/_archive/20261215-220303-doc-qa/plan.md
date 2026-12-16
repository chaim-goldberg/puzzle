# Ask My Docs

A small local app for asking questions about a folder of my own documents (PDFs, Word
files, slide decks). Python backend, simple web page front end. Runs on my laptop; nothing
leaves the machine.

## What it does

1. **Ingest.** Point it at a folder. It pulls the text out of every file. PDFs are most of
   it, but there are also .docx and .pptx files; ideally everything becomes clean Markdown
   with headings kept, because headings help later.
2. **Chunk.** Long documents get split into overlapping pieces of a few hundred tokens that
   respect paragraph and heading boundaries.
3. **Embed.** Each chunk becomes a vector using a small local model (no API calls).
4. **Store.** Vectors and their source info (file, page) go into a local vector store on disk
   that survives restarts and can filter by folder.
5. **Answer.** A question is embedded, the closest chunks are pulled back, and a local or
   hosted model writes an answer with citations to file and page. The prompt and citation
   format are mine to write.
6. **Re-index on change.** Watch the folder and re-ingest files that change.

## Nice to have

- A progress bar during ingest.
- Retry when the model call fails.

## Constraints

- Python 3.12, MIT licensed, published on GitHub.
- Free tools only.
