# xbox-game-porting

A [Claude Code](https://claude.com/claude-code) skill for porting **original Xbox** (2001) games to **Linux and Android** as native programs, by static recompilation with [xboxrecomp](https://github.com/sp00nznet/xboxrecomp).

It is the written-down experience of seven games: which problems came up, how their causes were found, what fixed them, and what turned out not to help.

## What is inside

- `xbox-game-porting/SKILL.md`: the workflow from the disc to a release, how to attack any problem, ten lessons that cost the most time
- `references/`
  - [bring-up.md](xbox-game-porting/references/bring-up.md): disc, project, D3D offsets per XDK version, settings, missing functions
  - [symptoms.md](xbox-game-porting/references/symptoms.md): symptom, cause, check and fix, in tables
  - [finding-bugs.md](xbox-game-porting/references/finding-bugs.md): eight ways to look for a cause
  - [graphics.md](xbox-game-porting/references/graphics.md): what the NV2A does that a plain renderer misses, widescreen
  - [performance.md](xbox-game-porting/references/performance.md): what helped, with numbers, and what did not
  - [android.md](xbox-game-porting/references/android.md), [testing-and-release.md](xbox-game-porting/references/testing-and-release.md), [case-studies.md](xbox-game-porting/references/case-studies.md)
- `scripts/`: tools that work on any game's `default.xbe`. They read a disc, find D3D's addresses and missed functions, search code by string or constant, profile without `perf`, and run the original machine code beside the port to find the first wrong result

The tools are useful without Claude too.

## Install

With npx (Node 16.7 or newer, straight from GitHub):

```sh
npx github:Noneawe/xbox-game-porting-skill            # into ~/.claude/skills
npx github:Noneawe/xbox-game-porting-skill --project  # into ./.claude/skills
npx github:Noneawe/xbox-game-porting-skill --force    # overwrite an existing copy
npx github:Noneawe/xbox-game-porting-skill --uninstall
```

Or by hand:

```sh
git clone https://github.com/Noneawe/xbox-game-porting-skill
cp -r xbox-game-porting-skill/xbox-game-porting ~/.claude/skills/
```

Start a new session and ask, for example: *"Port this Xbox game to Linux, the disc image is in this folder."*

The scripts need Python 3.8 or newer; some need `pip install capstone`. `native-diff` needs x86 Linux and a GCC that can build 32-bit programs.

## Limits

- Measured on one weak PC and two phones. Other machines will give other numbers.
- Most of the ports were tested at the start of their levels, not played through.
- Some fixes exist only in the toolkit copies inside the ports, not in upstream xboxrecomp. The skill marks the switches it knows to be such.
- You need your own copy of a game. There is no game data or game code here, and none may be added.

## Thanks to

[xboxrecomp](https://github.com/sp00nznet/xboxrecomp) by sp00nznet and contributors, [Takedawn](https://github.com/xenophobentx/takedawn) and [its fork](https://github.com/xenophobentx/xboxrecomp) by xenophobentx and contributors, and [xemu](https://github.com/xemu-project/xemu).

Written with AI assistance (Claude). Not affiliated with Microsoft or any game's publisher; names of games belong to their owners.

## License

MIT, see [LICENSE](LICENSE).
