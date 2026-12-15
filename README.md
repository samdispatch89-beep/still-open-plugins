# Still Open plugins

Claude Code plugins used to make the Still Open channel's documentary videos.

## cinematic-documentary-shorts

Makes vertical (9:16) documentary Shorts of 30-60 seconds at cinematic quality. Everything renders in a cloud Linux workspace with free tools: the Kokoro narrator, a soundfont score, and code-drawn scenes. Captions are burned in, and the output is -14 LUFS.

Install in Claude Code:

```
/plugin marketplace add samdispatch89-beep/still-open-plugins
/plugin install cinematic-documentary-shorts@still-open-plugins
```

The skill is in `cinematic-documentary-shorts/skills/cinematic-documentary-shorts/SKILL.md`. It starts with `scripts/setup.sh`.

Scene code uses `/home/claude/...` paths, which are the cloud workspace's paths. Change them if your workspace differs.
