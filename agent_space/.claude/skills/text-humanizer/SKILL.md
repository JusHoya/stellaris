---
name: text-humanizer
description: "Remove AI artifacts and match human expert writing style. Use when polishing generated text."
---

# Text Humanizer ("Blading")

Style transfer to remove AI artifacts and match human expert writing.

## AI Tells to Remove

### Structural Patterns
- Excessive bullet points
- Over-structured paragraphs
- Formulaic transitions

### Phrase Patterns
- "It's important to note that..."
- "In conclusion..."
- "As an AI..."
- "Let me explain..."
- "Firstly... Secondly... Thirdly..."

### Word Choices
- "Utilize" → "Use"
- "Commence" → "Start"
- "Endeavor" → "Try"
- "Subsequently" → "Then"
- "Furthermore" → [just continue]

## Humanization Techniques

### Add Personality
- Include occasional colloquialisms
- Use contractions (don't, can't, won't)
- Add personal observations

### Vary Rhythm
- Mix sentence lengths
- Use fragments occasionally
- Break grammar rules intentionally

### Add Imperfection
- Occasional tangents
- Acknowledge uncertainty
- Show thought process

## Before/After Examples

### Before (AI)
> It is important to note that the implementation of this algorithm requires careful consideration of various factors. Firstly, one must ensure that the data is properly preprocessed. Subsequently, the model parameters should be optimized.

### After (Human)
> This algorithm is tricky to get right. You'll need clean data first—garbage in, garbage out. Then comes the fun part: tuning those parameters until something actually works.

## Validation Checklist

- [ ] No formulaic transitions
- [ ] Uses contractions naturally
- [ ] Sentence lengths vary
- [ ] Has personality/voice
- [ ] Reads like an expert wrote it
