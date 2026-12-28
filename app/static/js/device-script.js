function editSignal(slot, signal, role) {
    const canSimulate = role === 'admin';
    const dialog = byId('editor'),
        form = dialog.querySelector('form');
    byId('signal-title').textContent = slot;
    dialog.querySelector('[role=alert]').textContent = '';
    form.elements.namedItem('name').value = signal?.name || '';
    form.elements.unit.value = signal?.unit || (slot.startsWith('D') ? 'бит' : '');
    byId('reading-field').hidden = byId('break-field').hidden = !canSimulate;
    byId('master-note').hidden = canSimulate;
    form.elements.val.disabled = form.elements.broken.disabled = !canSimulate;
    form.elements.val.value = signal ? signal.val ?? '' : 0;
    form.elements.min_val.value = signal?.min_val ?? 0;
    form.elements.max_val.value = signal?.max_val ?? (slot.startsWith('D') ? 1 : 100);
    form.elements.broken.checked = signal?.broken ?? false;
    byId('cancel').onclick = () => dialog.close();
    form.onsubmit = e => {
        e.preventDefault();
        save('/signals/', {
            ...Object.fromEntries(new FormData(form)),
            ...(canSimulate ? {broken: form.elements.broken.checked} : {}),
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
    const canEdit = role === 'admin' || role === 'master';
    byId('edit-heading').hidden = !canEdit;
    document.querySelector('tbody').replaceChildren();
    for (const slot of slots) {
        const signal = device.signals[slot];
        const row = document.querySelector('tbody').insertRow();
        row.id = slot.replace(' ', '-');
        const lamp = element('i', '', 'dot');
        const fault = device.raw === 'Сбой питания';
        lamp.style.background = !signal ? '#bdc9d1' : fault || signal.broken ? '#db3636' : signal.val === null ? '#367eb5' : signal.health === 'Предупреждение' ? '#df9b00' : '#009954';
        row.insertCell().append(lamp, slot);
        row.insertCell().textContent = signal?.name || 'Не подключен';
        const value = row.insertCell();
        const unavailable = fault || signal?.broken || signal?.val === null;
        value.textContent = !signal || unavailable ? '—' : signal.val + ' ' + signal.unit;
        row.insertCell().textContent = signal ? signal.min_val + ' … ' + signal.max_val : '—';
        const state = row.insertCell();
        state.textContent = !signal ? '—' : signal.broken ? 'Обрыв датчика' :
            fault ? device.raw : signal.health;
        if (signal && (fault || signal.broken)) state.className = 'bad';
        else if (signal?.health === 'Предупреждение') state.className = 'warning';
        if (!canEdit) continue;
        const actions = row.insertCell();
        actions.append(button(signal ? 'Изменить' : 'Подключить', () => editSignal(slot, signal, role), 'secondary'));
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
    const {device} = data;
    byId('device-ip').textContent = data.ip;
    byId('front').innerHTML = data.drawing;
    const style = device.fault === 'Норма' ? 'ok' : device.fault === 'Предупреждение' ? 'warning' : 'bad';
    const status = device.issues.length ? device.issues.join(' · ') : device.fault;
    byId('status').replaceChildren(element('b', status, style));
    const {low, high, min_temp, max_temp} = device.limits;
    byId('limits').textContent =
        `Допустимое питание: ${low.toLocaleString('ru-RU')}–${high.toLocaleString('ru-RU')} В. ` +
        `Допустимый диапазон температур: ${min_temp}–${max_temp} °C.`;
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
        metrics.append(element('span', 'Питание ' + device.voltage + ' В'),
            element('span', 'Температура ' + device.temperature + ' °C'));
        showChannels(data, role);
    }
    byId('live').textContent = data.power ? 'Мощность равна произведению напряжения и тока.' : 'Границы диапазона канала входят в норму.';
}

// У мастера и оператора обновляем карточку, если данные изменились.
function watchDevice(previous, role) {
    setTimeout(async () => {
        try {
            const data = await fetchAPI('/devices/' + pageId);
            if (data.device.name !== previous.device.name) return location.reload();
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
        site
    } = data;
    setPath(site, cabinet);
    document.querySelector('h1').textContent = device.name + ' · ' + device.inventory;

    const info = byId('description');
    const source = link('ОВЕН ' + device.name + ' ↗', data.source);
    source.target = '_blank';
    source.rel = 'noopener';
    const ip = element('span', '');
    ip.id = 'device-ip';
    const row = element('p', '');
    row.append('IP ', ip);
    if (role === 'admin' || role === 'master') {
        const dialog = byId('ip-editor');
        const form = dialog.querySelector('form');
        row.append(' ', button('Изменить IP', () => {
            form.elements.ip.value = ip.textContent;
            dialog.querySelector('[role=alert]').textContent = '';
            dialog.showModal();
            form.elements.ip.select();
        }, 'secondary'));
        form.querySelector('button[type=button]').onclick = () => dialog.close();
        form.onsubmit = event => {
            event.preventDefault();
            save('/devices/' + pageId + '/ip', {ip: form.elements.ip.value.trim()});
        };
    }
    info.append(element('b', data.label + ' · ' + data.group), element('p', data.summary), row);
    info.append(source);
    renderReadings(data, role);
    if (role !== 'admin') watchDevice(data, role);
    if (role === 'admin') {
        const panel = byId('parameters');
        const form = panel.querySelector('form');
        panel.hidden = false;
        byId('current-field').hidden = !data.power;
        form.elements.load_current.disabled = !data.power;
        for (const input of form.querySelectorAll('input')) input.value = device[input.name];
        form.onsubmit = event => {
            event.preventDefault();
            const params = {};
            for (const [key, value] of new FormData(form)) params[key] = Number(value);
            save('/devices/' + pageId + '/parameters', params);
        };
        manage('device', device, pageUrl('cabinet', cabinet.id), await fetchAPI('/devices/models'));
    }
});
