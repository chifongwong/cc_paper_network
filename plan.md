# Purpose

Create a CLI tool, that receive a paper id as parameter, then search for all related papers to build a bibilography network.

# Method

## Tech

Python and Obsidian.

## Workflow

1. User run the command to launch the CLI tools. The command contains InspireHEP citekey of a paper as "seed paper".
2. The tool searches for all reference papers (R0) of the seed paper and all papers (C0) who cited the seed paper, using InspireHEP API (yes, we focus on only HEP papers).
3. The tool will then search for all reference papers of the C0 papers.

## Naming the paper

All paper will be named by its InspireHEP citekey.

## Paper entry

For each paper searched, the tool will create a markdown file to write down information of the paper. Reference papers will be presented as obsidian links (using syntax `[[ref1]]`).

## Vault

All these markdown files representing the papers will be put inside a new directory (a vault in Obsidian) named after the seed paper.
