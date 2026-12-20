const tabs = [...document.querySelectorAll('[role="tab"]')];
function activate(tab) {
  for (const item of tabs) {
    const selected = item === tab;
    item.setAttribute('aria-selected', String(selected));
    item.tabIndex = selected ? 0 : -1;
    document.getElementById(item.getAttribute('aria-controls')).hidden = !selected;
  }
}
for (const tab of tabs) {
  tab.addEventListener('click', () => activate(tab));
  tab.addEventListener('keydown', (event) => {
    let index = tabs.indexOf(tab);
    if (event.key === 'ArrowRight' || event.key === 'ArrowDown') index = (index + 1) % tabs.length;
    else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') index = (index + tabs.length - 1) % tabs.length;
    else if (event.key === 'Home') index = 0;
    else if (event.key === 'End') index = tabs.length - 1;
    else return;
    event.preventDefault();
    activate(tabs[index]);
    tabs[index].focus();
  });
}

function studyRows(panel, labels, data) {
  return labels.map((name, i) => {
    const row = document.createElement('div');
    const title = document.createElement('strong');
    title.textContent = name;
    const grid = document.createElement('div');
    grid.className = 'pin-grid';
    grid.setAttribute('aria-hidden', 'true');
    const cells = data[i].map(() => grid.appendChild(document.createElement('span')));
    const summary = document.createElement('span');
    row.append(title, grid, summary);
    panel.querySelector('.pin-results').append(row);
    return {cells, summary};
  });
}

function pinStudy() {
  const control = document.getElementById('pin-diameter');
  const gaps = JSON.parse(document.getElementById('pin-data').textContent);
  const panel = document.getElementById('diameter-panel');
  const rows = studyRows(panel, ['Source', 'Local mesh sharing', 'WEB job 400'], gaps);
  function update() {
    const diameter = Number(control.value);
    const label = (diameter / 1000).toFixed(3) + ' mm';
    document.getElementById('pin-value').textContent = label;
    control.setAttribute('aria-valuetext', label);
    rows.forEach(({cells, summary}, i) => {
      const values = gaps[i].map(gap => gap + (19960 - diameter) / 2);
      cells.forEach((cell, j) => {
        cell.classList.toggle('clear', values[j] > 0);
        cell.title = 'Tray ' + Math.floor(j / 9) + ' · seat ' + j % 9 + ' · ' + values[j].toFixed(3) + ' µm';
      });
      summary.textContent = values.filter(v => v > 0).length + ' / 36 clear · minimum ' +
        Math.min(...values).toFixed(2) + ' µm';
    });
  }
  control.addEventListener('input', update);
  document.getElementById('pin-reset').addEventListener('click', () => {
    control.value = control.defaultValue;
    update();
  });
  update();
  panel.hidden = false;
}
pinStudy();

function entryStudy() {
  const panel = document.getElementById('entry-study');
  const control = document.getElementById('entry-depth');
  const limits = JSON.parse(document.getElementById('entry-data').textContent);
  const rows = studyRows(panel, ['Fixture axes', 'WEB box centres'], limits);
  function update() {
    const depth = Number(control.value) / 1000;
    const label = depth.toFixed(3) + ' mm';
    document.getElementById('entry-value').textContent = label;
    control.setAttribute('aria-valuetext', label);
    rows.forEach(({cells, summary}, i) => {
      let clear = 0, unresolved = 0;
      cells.forEach((cell, j) => {
        const bracket = limits[i][j];
        const passes = !bracket || depth <= bracket[0];
        const uncertain = !passes && depth < bracket[1];
        clear += Number(passes);
        unresolved += Number(uncertain);
        cell.classList.toggle('clear', passes);
        cell.classList.toggle('unresolved', uncertain);
        cell.title = 'Tray ' + Math.floor(j / 9) + ' · seat ' + j % 9 + ' · ' +
          (bracket ? 'contact near ' + bracket[1].toFixed(4) + ' mm' : 'full passage');
      });
      summary.textContent = clear + ' / 36 clear · ' + (36 - clear - unresolved) + ' contact' +
        (unresolved ? ' · ' + unresolved + ' unresolved' : '');
    });
  }
  control.addEventListener('input', update);
  update();
  panel.hidden = false;
}
entryStudy();

function ringStudy() {
  const panel = document.getElementById('ring-study');
  const data = JSON.parse(document.getElementById('ring-data').textContent);
  const stock = document.getElementById('ring-stock');
  const controls = ['ring-x', 'ring-z'].map(id => document.getElementById(id));
  const rows = studyRows(panel, ['WEB export', 'Source replay', 'Collision proxy'], [data, data, data]);
  function update() {
    const [x, z] = controls.map(control => {
      const value = Number(control.value);
      const label = value + ' µm';
      document.getElementById(control.id + '-value').textContent = label;
      control.setAttribute('aria-valuetext', label);
      return (value + 200) / 100;
    });
    const nominal = Number(stock.value);
    const adjustment = nominal ? (19200 - nominal - 10) / 2 - 25 : 0;
    const passes = v => nominal ? v >= 0 : v > 0;
    rows.forEach(({cells, summary}, i) => {
      const margins = data.map(seat => seat[5 * x + z][i] + adjustment);
      cells.forEach((cell, j) => {
        cell.classList.toggle('clear', passes(margins[j]));
        cell.title = 'Tray ' + Math.floor(j / 9) + ' · seat ' + j % 9 + ' · ' + margins[j].toFixed(2) + ' µm';
      });
      summary.textContent = margins.filter(passes).length + (nominal ? ' / 36 pass · min surplus ' : ' / 36 clear · minimum ') +
        Math.min(...margins).toFixed(2) + ' µm';
    });
  }
  stock.addEventListener('change', update);
  controls.forEach(control => control.addEventListener('input', update));
  document.getElementById('ring-reset').addEventListener('click', () => {
    controls.forEach(control => { control.value = '0'; });
    update();
  });
  update();
  panel.hidden = false;
}
ringStudy();
