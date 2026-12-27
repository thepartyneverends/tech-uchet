function editSignal(slot, signal) {
    const dialog = byId('editor'),
        form = dialog.querySelector('form');
    byId('signal-title').textContent = slot;
    dialog.querySelector('[role=alert]').textContent = '';
    form.elements.namedItem('name').value = signal?.name || '';
    form.elements.unit.value = signal?.unit || (slot.startsWith('D') ? 'бит' : '');
    form.elements.val.value = signal?.val ?? 0;
    form.elements.min_val.value = signal?.min_val ?? 0;
    form.elements.max_val.value = signal?.max_val ?? (slot.startsWith('D') ? 1 : 100);
    form.elements.broken.checked = signal?.broken ?? false;
    byId('cancel').onclick = () => dialog.close();
    form.onsubmit = e => {
        e.preventDefault();
        save('/signals/', {
            ...Object.fromEntries(new FormData(form)),
            broken: form.elements.broken.checked,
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
        slots
    } = data;
    byId('counter').textContent = 'Каналы · подключено ' + Object.keys(device.signals).length + ' из ' + slots.length;
    byId('edit-heading').hidden = role !== 'admin';
    document.querySelector('tbody').replaceChildren();
    for (const slot of slots) {
        const signal = device.signals[slot];
        const row = document.querySelector('tbody').insertRow();
        row.id = slot.replace(' ', '-');
        const lamp = element('i', '', 'dot');
        const fault = ['Сбой питания', 'Нет связи', 'Ошибка канала'].includes(device.raw);
        lamp.style.background = !signal ? '#bdc9d1' : fault || signal.broken ? '#db3636' : signal.health === 'Предупреждение' ? '#df9b00' : '#009954';
        row.insertCell().append(lamp, slot);
        row.insertCell().textContent = signal?.name || 'Не подключен';
        const value = row.insertCell();
        const unavailable = !data.position || fault || signal?.broken;
        value.textContent = !signal || unavailable ? '—' : signal.val + ' ' + signal.unit;
        row.insertCell().textContent = signal ? signal.min_val + ' … ' + signal.max_val : '—';
        const state = row.insertCell();
        state.textContent = !signal ? '—' : signal.broken ? 'Обрыв датчика' :
            fault ? device.raw : !data.position ? 'Нет связи' : signal.health;
        if (signal && (fault || signal.broken)) state.className = 'bad';
        else if (signal?.health === 'Предупреждение') state.className = 'warning';
        if (role !== 'admin') continue;
        const actions = row.insertCell();
        actions.append(button(signal ? 'Изменить' : 'Подключить', () => editSignal(slot, signal), 'secondary'));
        if (signal) actions.append(' ', button('Удалить', () => {
            if (confirm('Удалить сигнал с ' + slot + '?')) save('/signals/', {
                op: 'remove',
                device: pageId,
                slot,
                previous: String(signal.id)
            }, '#' + row.id);
        }, 'danger'));
    }
}

function renderReadings(data, role) {
    const {device, position} = data;
    byId('front').innerHTML = data.drawing;
    const style = device.fault === 'Норма' ? 'ok' : device.fault === 'Предупреждение' ? 'warning' : 'bad';
    byId('status').replaceChildren(element('b', device.fault, style));
    const metrics = byId('metrics');
    metrics.replaceChildren();
    byId('channels').hidden = Boolean(data.power);
    if (data.power) {
        byId('status').append(element('h2', 'Диагностика блока питания'));
        ['Выходное напряжение', 'Выходной ток', 'Температура блока', 'Мощность нагрузки'].forEach((label, i) => {
            const item = element('div', label);
            item.append(element('b', data.readings[i]));
            metrics.append(item);
        });
    } else {
        const missing = !position || device.raw === 'Нет связи';
        metrics.append(element('span', 'Питание ' + (missing ? '—' : device.raw === 'Сбой питания' ? '17 В' : '24 В')),
            element('span', 'Температура ' + (missing ? '—' : device.raw === 'Перегрев' ? '82 °C' : '37 °C')));
        for (const item of device.service) {
            const value = missing || device.raw === 'Сбой питания' ? '—' : item.val + ' ' + item.unit;
            metrics.append(element('span', item.name + ' ' + value));
        }
        showChannels(data, role);
    }
    byId('live').textContent = 'Показания задаёт администратор. Границы диапазона входят в норму.';
}

// У мастера и оператора обновляем карточку, если администратор изменил данные.
function watchDevice(previous, role) {
    setTimeout(async () => {
        try {
            const data = await fetchAPI('/devices/' + pageId);
            if (data.position !== previous.position) return location.reload();
            if (JSON.stringify(data.device) !== JSON.stringify(previous.device) || byId('live').classList.contains('bad')) {
                renderReadings(data, role);
                byId('live').classList.remove('bad');
            }
            previous = data;
        } catch {
            byId('live').classList.add('bad');
            byId('live').textContent = 'Нет связи с сервером. Отображены последние сохранённые данные.';
        }
        watchDevice(previous, role);
    }, 3000);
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

    const info = byId('description');
    const source = link('ОВЕН ' + device.name + ' ↗', data.source);
    source.target = '_blank';
    source.rel = 'noopener';
    info.append(element('b', data.label + ' · ' + data.group), element('p', data.summary), element('p', 'IP ' + data.ip + ' / 16'),
        element('p', position ? 'Ethernet · позиция ' + position : 'Ethernet не подключён. Показания недоступны.'));
    if (role !== 'operator') info.append(link('Настроить в щите', pageUrl('cabinet', cabinet.id) + '#lan'), element('br'));
    info.append(source);
    renderReadings(data, role);
    if (role !== 'admin') watchDevice(data, role);
    if (role === 'admin') {
        const form = section('Состояние устройства');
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
