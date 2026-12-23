# MVP Descriptor: Very Good Designs Hub

> **Scope Guardrail for Autonomous Agents (Grace / Eddi / A.R.T.H.U.R.):** Stay strictly within this MVP. Do not invent out-of-scope features or bloat.

## Core MVP
Static GitHub Pages landing page (`index.html`, `app.js`, `projects.json`, `styles.css`) showcasing Very Good Designs audio & hardware projects.

## In-Scope
Static hub layout, `projects.json` catalog accuracy, accessibility, and zero-build GitHub Pages compatibility.

## Out-of-Scope / Guardrails
Adding a build step/bundler or duplicating source code from nested plugin repos (`Cosmic-Rays`, `Tape-Echo`).

## Primary Verification
`node --check app.js`
