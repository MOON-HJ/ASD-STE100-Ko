#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');

// Claude Code는 훅 출력이 10,000자를 넘으면 파일로 빼고 미리 보기만 넘긴다.
const MAX_CHARS = 9500;
const BLOCK = /<!-- asd-ste100-ko:block -->\r?\n([\s\S]*?)\r?\n<!-- \/asd-ste100-ko:block -->/;

const FALLBACK_BLOCK = [
  'ASD-STE100-Ko 규칙을 답변과 문서에 적용합니다.',
  '',
  '1. 첫 줄에 결론을 쓰세요. 답변은 개조식으로 쓰고 항목을 명사형으로 끝내세요("분리 완료", "확인 필요").',
  '2. 문서는 완결문으로 쓰세요. 절차문은 15어절, 설명문은 20어절 이하로 쓰세요.',
  '3. 굵은 글씨, 이모지, em-dash, 인사말, 맺음말을 쓰지 마세요.',
  '4. 코드, 식별자, 명령, 경로, 제품 이름은 바꾸지 마세요.',
  '5. 확실하지 않으면 "확인 필요"라고 쓰세요.',
].join('\n');

function roots(pluginRoot, hookDir) {
  const list = [];
  if (pluginRoot) {
    list.push(pluginRoot);
  }
  list.push(path.join(hookDir, '..', '..'));
  return list;
}

function findFile(pluginRoot, hookDir, relative) {
  for (const root of roots(pluginRoot, hookDir)) {
    const candidate = path.resolve(root, ...relative);
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  return '';
}

function extractBlock(content) {
  const match = BLOCK.exec(content);
  return match ? match[1].trim() : '';
}

function readBlock(promptPath) {
  if (!promptPath) {
    return '';
  }
  try {
    return extractBlock(fs.readFileSync(promptPath, 'utf8'));
  } catch (error) {
    return '';
  }
}

function header(skillPath) {
  if (!skillPath) {
    return '전체 규칙은 이 플러그인의 skills/asd-ste100-ko/SKILL.md에 있습니다. 점검을 요청받거나 규칙 번호를 적어야 하면 그 파일을 먼저 읽으세요.';
  }
  const catalog = path.join(path.dirname(skillPath), 'references', 'rule-catalog.md');
  return `전체 규칙: ${skillPath}\n규칙 번호: ${catalog}\n점검을 요청받거나 규칙 번호를 적어야 하면 위 파일을 먼저 읽으세요.`;
}

function buildContext(block, skillPath) {
  const body = block || FALLBACK_BLOCK;
  const out = `${header(skillPath)}\n\n${body}`;
  if (out.length > MAX_CHARS) {
    return `${header(skillPath)}\n\n${FALLBACK_BLOCK}`;
  }
  return out;
}

function output(context) {
  return JSON.stringify({
    hookSpecificOutput: {
      hookEventName: 'SessionStart',
      additionalContext: context,
    },
  });
}

function main() {
  const pluginRoot = process.env.CLAUDE_PLUGIN_ROOT || process.env.PLUGIN_ROOT || '';
  const skillPath = findFile(pluginRoot, __dirname, ['skills', 'asd-ste100-ko', 'SKILL.md']);
  const block = readBlock(findFile(pluginRoot, __dirname, ['prompts', 'system-prompt.md']));
  process.stdout.write(output(buildContext(block, skillPath)));
}

if (require.main === module) {
  main();
}

module.exports = {
  FALLBACK_BLOCK,
  MAX_CHARS,
  buildContext,
  extractBlock,
  findFile,
  header,
  output,
};
