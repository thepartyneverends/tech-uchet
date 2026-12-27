// Общие формы объектов, щитов и устройств
async function save(endpoint, data, url = location.href) {
    try {
        const result = await fetchAPI(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        sessionStorage.setItem('notice', result.message);
        if (new URL(url, location.href).pathname === location.pathname && new URL(url, location.href).search === location.search) {
            location.hash = new URL(url, location.href).hash;
            location.reload();
        } else location.assign(url);
    } catch (error) {
        const dialog = document.querySelector('dialog[open]');
        if (dialog) dialog.querySelector('[role=alert]').textContent = error.message;
        else showToast(error.message, 'error');
    }
}

function button(label, action, style = '') {
    const b = element('button', label, style);
    b.type = 'button';
    b.onclick = action;
    return b;
}

function section(title) {
    const details = element('details'),
        form = element('form');
    details.append(element('summary', title), form);
    byId('controls').append(details);
    return form;
}

function field(name, placeholder, value = '') {
    const input = element('input');
    Object.assign(input, {
        name,
        placeholder,
        value,
        required: true
    });
    return input;
}

function modelPicker(form, models, current = '') {
    const select = element('select'),
        preview = element('span', '', 'devpreview');
    select.name = 'name';
    select.required = true;
    select.add(new Option('Выберите модель ОВЕН', ''));
    const groups = new Map();
    for (const model of models) {
        if (!groups.has(model.group)) {
            const group = element('optgroup');
            group.label = model.group;
            groups.set(model.group, group);
            select.append(group);
        }
        groups.get(model.group).append(new Option('ОВЕН ' + model.name, model.name));
    }
    select.value = current;
    select.onchange = () => {
        preview.innerHTML = models.find(m => m.name === select.value)?.drawing || ''
    };
    select.onchange();
    form.append(select, preview);
}

function addForm(table, parent = {}, models = []) {
    const names = {
        site: 'объект',
        cabinet: 'электрощит',
        device: 'устройство'
    };
    const form = section('+ Добавить ' + names[table]);
    if (table === 'device') {
        modelPicker(form, models);
        form.append(field('inventory', 'Инвентарный номер'), element('small', 'После регистрации подключите Ethernet отдельно.'));
    } else form.append(field('name', 'Название'));
    form.append(element('button', 'Добавить'));
    form.onsubmit = e => {
        e.preventDefault();
        save('/sites/edit', {
            table,
            op: 'add',
            ...parent,
            ...Object.fromEntries(new FormData(form))
        })
    };
}

function manage(table, item, parentUrl, models = []) {
    const form = section('Изменить · ' + item.name);
    if (table === 'device') modelPicker(form, models, item.name);
    else form.append(field('name', 'Название', item.name));
    const data = {
        table,
        id: item.id
    };
    form.append(element('button', table === 'device' ? 'Сменить модель' : 'Переименовать'),
        button('Удалить', () => {
            if (confirm('Удалить запись? Назначения каналов удаляемого устройства также будут удалены.')) save('/sites/edit', {
                ...data,
                op: 'delete'
            }, parentUrl)
        }, 'danger'));
    form.onsubmit = e => {
        e.preventDefault();
        save('/sites/edit', {
            ...data,
            op: 'rename',
            name: form.elements.namedItem('name').value
        })
    };
}
