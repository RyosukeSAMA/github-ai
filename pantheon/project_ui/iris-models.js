// Shared by Web and Desktop. A provider change previews a model until Save.
window.irisModelPicker = function (provider, select, custom, data) {
  const drafts = {...data.image_defaults, ...data.image_models};
  let active = data.settings.image_provider;
  drafts[active] = data.settings.image_model;
  provider.value = active;

  function model() {
    return select.value || custom.value.trim();
  }

  function showCustom() {
    custom.parentElement.hidden = !!select.value;
    custom.disabled = !!select.value;
    custom.required = !select.value;
  }

  function render() {
    const choices = data.image_choices?.[active] || {};
    const id = drafts[active] || '';
    select.replaceChildren();
    for (const [value, name] of Object.entries(choices)) {
      select.add(new Option(name, value));
    }
    select.add(new Option('Custom model ID…', ''));
    select.value = Object.hasOwn(choices, id) ? id : '';
    custom.value = select.value ? '' : id;
    showCustom();
  }

  provider.onchange = () => {
    drafts[active] = model();
    active = provider.value;
    render();
  };
  select.onchange = showCustom;
  render();
  return model;
};
