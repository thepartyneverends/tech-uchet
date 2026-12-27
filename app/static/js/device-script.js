// Показания обновляются без повторной загрузки карточки.
function reading(key) {
    const output = element('b', '—');
    output.dataset.key = key;
    return output;
}
async function refreshValues() {
    try {
        const values = await fetchAPI('/signals/values');
        document.querySelectorAll('[data-key]').forEach(node => node.textContent = values[node.dataset.key] ?? '—');
        byId('live').textContent = 'Обновлено в ' + new Date().toLocaleTimeString();
    } catch (error) {
        document.querySelectorAll('[data-key]').forEach(node => node.textContent = '—');
        byId('live').textContent = 'Обновление недоступно';
    }
    setTimeout(refreshValues, 2000);
}

function editSignal(slot, signal, states) {
    const dialog = byId('editor'),
        form = dialog.querySelector('form');
    byId('signal-title').textContent = slot;
    dialog.querySelector('[role=alert]').textContent = '';
    form.elements.namedItem('name').value = signal?.name || '';
    form.elements.unit.value = signal?.unit || (slot.startsWith('D') ? 'бит' : '');
    form.elements.val.value = signal?.val ?? 0;
    form.elements.health.replaceChildren(...states.map(state => new Option(state, state)));
    form.elements.health.value = signal?.health || states[0];
    byId('cancel').onclick = () => dialog.close();
    form.onsubmit = e => {
        e.preventDefault();
        save('/signals/', {
            ...Object.fromEntries(new FormData(form)),
            op: 'save',
            device: pageId,
            slot,
            previous: String(signal?.id ?? '')
        }, '#' + slot.replace(' ', '-'));
    };
    dialog.showModal();
}

function showChannels(data, role) {
    const {
        device,
        slots,
        states
    } = data;
    byId('counter').textContent = 'Каналы · подключено ' + Object.keys(device.signals).length + ' из ' + slots.length;
    byId('edit-heading').hidden = role === 'operator';
    for (const slot of slots) {
        const signal = device.signals[slot];
        const row = document.querySelector('tbody').insertRow();
        row.id = slot.replace(' ', '-');
        const lamp = element('i', '', 'dot');
        const fault = ['Сбой питания', 'Нет связи', 'Ошибка канала'].includes(device.raw);
        lamp.style.background = !signal ? '#bdc9d1' : fault || signal.health === 'Ошибка' ? '#db3636' : signal.health === 'Предупреждение' ? '#df9b00' : '#009954';
        row.insertCell().append(lamp, slot);
        row.insertCell().textContent = signal?.name || 'Не подключен';
        const value = row.insertCell();
        if (signal) value.append(reading(signal.id), ' ' + signal.unit);
        else value.textContent = '—';
        row.insertCell().textContent = signal ? (fault ? device.raw : signal.health) : '—';
        if (role === 'operator') continue;
        const actions = row.insertCell();
        if (!signal || role === 'admin') actions.append(button(signal ? 'Изменить' : 'Подключить', () => editSignal(slot, signal, states), 'secondary'));
        if (signal && role === 'admin') actions.append(' ', button('Удалить', () => {
            if (confirm('Удалить сигнал с ' + slot + '?')) save('/signals/', {
                op: 'remove',
                device: pageId,
                slot,
                previous: String(signal.id)
            }, '#' + row.id);
        }, 'danger'));
    }
}

initPage(async role => {
    const data = await fetchAPI('/devices/' + pageId);
    const {
        device,
        cabinet,
        site,
        position
    } = data;
    setPath(site, cabinet);
    document.querySelector('h1').textContent = device.name + ' · ' + device.inventory;
    byId('front').innerHTML = data.drawing;
    const info = byId('description');
    const source = link('ОВЕН ' + device.name + ' ↗', data.source);
    source.target = '_blank';
    source.rel = 'noopener';
    info.append(element('b', data.label + ' · ' + data.group), element('p', data.summary), element('p', 'IP ' + data.ip + ' / 16'),
        element('p', position ? 'Ethernet · позиция ' + position : 'Ethernet не подключён. Показания недоступны.'));
    if (role !== 'operator') info.append(link('Настроить в щите', pageUrl('cabinet', cabinet.id) + '#lan'), element('br'));
    info.append(source);
    byId('status').append(element('b', device.fault, device.fault === 'Норма' ? 'ok' : 'bad'));
    const metrics = byId('metrics');
    if (data.power) {
        byId('channels').hidden = true;
        byId('status').append(element('h2', 'Диагностика блока питания'), element('small', 'Учебная имитация измерений · ' + data.power + ' В'));
        ['Выходное напряжение', 'Выходной ток', 'Температура блока', 'Мощность нагрузки'].forEach((label, i) => {
            const item = element('div', label);
            item.append(reading('ps' + pageId + '-' + i));
            metrics.append(item);
        });
    } else {
        const missing = !position || device.fault === 'Нет связи';
        metrics.append(element('span','Питание ' + (missing ? '—' : device.fault === 'Сбой питания' ? '17 В' : '24 В')), element('span','Температура ' + (missing ? '—' : device.fault === 'Перегрев' ? '82 °C' : '37 °C')));
        for (const item of device.service) metrics.append(item.name, reading(item.id), item.unit);
        showChannels(data, role);
    }
    refreshValues();
    if (role === 'admin') {
        const form = section('Имитация состояния');
        const select = element('select');
        for (const state of ['Норма', 'Перегрев', 'Сбой питания', 'Нет связи']) select.add(new Option(state, state));
        select.value = device.raw;
        form.append(select, element('button', 'Применить'));
        form.onsubmit = e => {
            e.preventDefault();
            save('/sites/edit', {
                op: 'fault',
                table: 'device',
                id: pageId,
                fault: select.value
            })
        };
        manage('device', device, pageUrl('cabinet', cabinet.id), await fetchAPI('/devices/models'));
    }
});
