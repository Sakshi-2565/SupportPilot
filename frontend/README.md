# SupportPilot

SupportPilot is a service desk workspace prototype for reviewing tickets, tracking service levels, and submitting support requests. It currently uses sample data stored in the browser; it does not connect to a ticketing, identity, email, or analytics service.

## Requirements

- Node.js 20.19+ or 22.12+

## Run locally

```sh
npm install
npm run dev
```

Open the local URL printed by Vite. To create a production build, run `npm run build`; to check code style, run `npm run lint`.

## Project structure

- `src/routes` contains file-based pages.
- `src/components` contains shared interface components.
- `src/lib/data.ts` contains the sample ticket and knowledge base records.
- `src/lib/store.tsx` contains the browser-side prototype state.

Changes made in this prototype are local to the current browser session and are not sent to a service desk.The frontend currently uses demo data and has not yet been connected to the project’s actual dataset or backend.
