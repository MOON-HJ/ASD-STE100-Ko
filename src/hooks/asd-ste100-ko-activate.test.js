'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const hook = require('./asd-ste100-ko-activate.js');

const ROOT = path.join(__dirname, '..', '..');
const SCRIPT = path.join(__dirname, 'asd-ste100-ko-activate.js');

function run(env = {}) {
  const raw = execFileSync('node', [SCRIPT], {
    input: JSON.stringify({ hook_event_name: 'SessionStart', cwd: os.tmpdir() }),
    env: { ...process.env, CLAUDE_PLUGIN_ROOT: '', PLUGIN_ROOT: '', ...env },
    encoding: 'utf8',
  });
  return { raw, parsed: JSON.parse(raw) };
}

test('출력은 SessionStart hookSpecificOutput JSON', () => {
  const { parsed } = run();
  assert.equal(parsed.hookSpecificOutput.hookEventName, 'SessionStart');
  assert.equal(typeof parsed.hookSpecificOutput.additionalContext, 'string');
});

test('출력 전체가 9,500자 이하', () => {
  const { raw } = run();
  assert.ok(raw.length <= hook.MAX_CHARS, `${raw.length}자`);
});

test('첫머리에 SKILL.md 절대 경로', () => {
  const context = run().parsed.hookSpecificOutput.additionalContext;
  const skill = path.resolve(ROOT, 'skills', 'asd-ste100-ko', 'SKILL.md');
  assert.ok(context.startsWith(`전체 규칙: ${skill}`));
});

test('규칙 블록은 prompts/system-prompt.md에서 읽음', () => {
  const block = hook.extractBlock(fs.readFileSync(path.join(ROOT, 'prompts', 'system-prompt.md'), 'utf8'));
  assert.ok(block.length > 1000);
  assert.ok(run().parsed.hookSpecificOutput.additionalContext.endsWith(block));
});

test('PLUGIN_ROOT에 파일이 없으면 훅 위치 기준으로 찾음', () => {
  const empty = fs.mkdtempSync(path.join(os.tmpdir(), 'asd-ste100-ko-'));
  const context = run({ PLUGIN_ROOT: empty }).parsed.hookSpecificOutput.additionalContext;
  assert.ok(context.includes(path.resolve(ROOT, 'skills', 'asd-ste100-ko', 'SKILL.md')));
});

test('블록이 없으면 내장 fallback', () => {
  const context = hook.buildContext('', '');
  assert.ok(context.endsWith(hook.FALLBACK_BLOCK));
  assert.ok(context.includes('skills/asd-ste100-ko/SKILL.md'));
});

test('블록이 상한을 넘으면 fallback', () => {
  const context = hook.buildContext('가'.repeat(hook.MAX_CHARS + 1), '/x/SKILL.md');
  assert.ok(context.endsWith(hook.FALLBACK_BLOCK));
});

test('출력 스타일 본문과 규칙 블록이 같음', () => {
  const block = hook.extractBlock(fs.readFileSync(path.join(ROOT, 'prompts', 'system-prompt.md'), 'utf8'));
  const style = fs.readFileSync(path.join(ROOT, 'output-styles', 'asd-ste100-ko.md'), 'utf8');
  const body = style.replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n/, '').trim();
  assert.equal(body, block);
  assert.match(style, /^---\nname: asd-ste100-ko\n/);
  assert.match(style, /\nkeep-coding-instructions: true\n/);
});
