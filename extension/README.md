# BEN10 — Chrome Extension with AI Pipeline

An autonomous Chrome Extension that acts as an AI-powered tool integration layer.

## Overview
- Parses live DOM from GitHub, LinkedIn, and LeetCode
- Extracts structured profile data
- Sends data through an AI rewriting pipeline
- Injects improved content back into the page
- Manages state via Chrome Storage API with tab-specific context isolation

## Architecture
- React (Popup UI)
- Chrome Extension API (V3 Manifest)
- Content Scripts (DOM injection)
- Background Service Workers (State & API calls)

## Status
🚧 In active development
