import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const cli = new URL('../bin/vkd-skills.js', import.meta.url);
const cliPath = cli.pathname;

function run(args, options = {}) {
  return execFileSync(process.execPath, [cliPath, ...args], {
    encoding: 'utf8',
    ...options,
  });
}

test('list exposes canvas', () => {
  const out = run(['list']);
  assert.match(out, /canvas/);
});

test('version is valid semver', () => {
  const out = run(['version']).trim();
  assert.match(out, /^\d+\.\d+\.\d+$/);
});

test('interactive selector documents checkbox controls', () => {
  const source = fs.readFileSync(cliPath, 'utf8');
  assert.match(source, /Space Select\/Unselect/);
  assert.match(source, /0\/Esc Back/);
  assert.match(source, /setRawMode\(true\)/);
  assert.match(source, /name === 'space'/);
});

test('non-TTY add supports 0 as back without creating project skills', () => {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'vkd-skills-'));
  const out = run(['add'], {
    cwd,
    input: '0\n',
    timeout: 5000,
  });
  assert.match(out, /Select skills to add/);
  assert.match(out, /0\. Back to main menu/);
  assert.doesNotMatch(out, /readline was closed|Error:/);
  assert.equal(fs.existsSync(path.join(cwd, 'skills')), false);
  fs.rmSync(cwd, { recursive: true, force: true });
});

test('list shows every skill, not the category folders', () => {
  const out = run(['list']);
  for (const name of ['canvas', 'corpus', 'icon-creation', 'skill-maker', 'status-notch', 'surgical-audit-fix']) {
    assert.match(out, new RegExp(`^  ${name}\\b`, 'm'));
  }
  for (const category of ['architecture', 'audit', 'design']) {
    assert.doesNotMatch(out, new RegExp(`^  ${category}$`, 'm'));
  }
});

test('info reports the category of a nested skill', () => {
  const out = run(['info', 'canvas']);
  assert.match(out, /Category: audit/);
  assert.match(out, /Summary: /);
});

test('add installs a nested skill flat into ./skills/<skill>/', () => {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'vkd-skills-'));
  run(['add', 'canvas', 'free-tier-cloudflare-workflow-architecture'], { cwd });
  assert.ok(fs.existsSync(path.join(cwd, 'skills', 'canvas', 'SKILL.md')));
  assert.ok(fs.existsSync(path.join(cwd, 'skills', 'free-tier-cloudflare-workflow-architecture', 'templates')));
  assert.equal(fs.existsSync(path.join(cwd, 'skills', 'audit')), false);
  fs.rmSync(cwd, { recursive: true, force: true });
});

test('export writes the skill folder', () => {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'vkd-skills-'));
  run(['export', 'status-notch'], { cwd });
  assert.ok(fs.existsSync(path.join(cwd, 'status-notch.skill', 'SKILL.md')));
  fs.rmSync(cwd, { recursive: true, force: true });
});

test('every skill passes the skill-maker validator (needs python3)', t => {
  const script = new URL('../skills/architecture/skill-maker/scripts/validate_skill.py', import.meta.url).pathname;
  const py = spawnSync('python3', [script], { encoding: 'utf8' });
  if (py.error) { t.skip('python3 not available'); return; }
  assert.equal(py.status, 0, py.stdout + py.stderr);
  assert.match(py.stdout, / 0 errors,/);
});
