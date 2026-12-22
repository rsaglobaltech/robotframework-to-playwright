// Playwright reporter: writes the values each migrated test typed, so they can be compared with the original.
import { appendFileSync } from 'node:fs';

export default class ActionsReporter {
  printsToStdio() {
    return false;
  }

  onTestEnd(test, result) {
    const typed = [];
    const walk = (steps) => {
      for (const step of steps) {
        const m = step.category === 'pw:api' && /^(?:Fill|Type) "([\s\S]*)"/.exec(step.title);
        if (m) typed.push(m[1].replace(/\\n/g, '\n'));
        walk(step.steps);
      }
    };
    walk(result.steps);
    const project = test.parent.project()?.name ?? '';
    for (const a of test.annotations.filter((x) => x.type === 'rf-id')) {
      appendFileSync(process.env.RFMIG_ACTIONS, JSON.stringify({ id: a.description, project, typed }) + '\n');
    }
  }
}
