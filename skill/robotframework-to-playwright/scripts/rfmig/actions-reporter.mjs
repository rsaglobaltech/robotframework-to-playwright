// Playwright reporter: writes the values each migrated test typed and what each suite cleanup did, so they can be compared with the original.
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
    const write = (line) => appendFileSync(process.env.RFMIG_ACTIONS, JSON.stringify({ project, ...line }) + '\n');
    const work = (steps) =>
      steps.flatMap((step) => {
        if (step.category !== 'pw:api') return work(step.steps);
        const text = /^(?:Fill|Type) "([\s\S]*)"/.exec(step.title);
        const method = /^(?:POST|PUT|PATCH|DELETE)\b/.exec(step.title);
        const click = /^(?:Click|Double click|Tap|Check|Uncheck)\b/.test(step.title);
        const found = text ? [`types ${text[1].replace(/\\n/g, '\n')}`] : method ? [`${method[0]} request`] : click ? ['click'] : [];
        return [...found, ...work(step.steps)];
      });
    // The steps of afterAll belong to the last test of the file.
    const cleanups = (steps) => {
      for (const step of steps) {
        if (step.title === '[suite-teardown]' && !step.error) write({ suite_teardown: work(step.steps) });
        else cleanups(step.steps);
      }
    };
    cleanups(result.steps);
    for (const a of test.annotations.filter((x) => x.type === 'rf-id')) {
      write({ id: a.description, typed });
    }
  }
}
