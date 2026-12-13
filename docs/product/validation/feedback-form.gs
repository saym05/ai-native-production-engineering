/**
 * Creates the Turaq feedback form in YOUR Google Drive. Nothing is sent to anyone.
 * How to run: https://script.google.com -> New project -> paste -> Run createTuraqForm -> allow.
 * The log prints the edit link and the link to share.
 */
function createTuraqForm() {
  var form = FormApp.create('Turaq: отзыв / feedback / пікір');
  form.setDescription(
    'RU: Анонимно, 3 минуты. Не пишите имя, телефон и адрес.\n' +
    'KZ: Анонимді, 3 минут. Атыңызды, телефоныңызды, мекенжайыңызды жазбаңыз.\n' +
    'EN: Anonymous, 3 minutes. Do not write your name, phone or address.');
  form.setCollectEmail(false);

  choice(form, 'Вы / Сіз / You', ['Снимаю / жалға аламын / renter', 'Сдаю / жалға беремін / lister']);
  choice(form, 'Когда вы в последний раз искали или сдавали квартиру? / When did you last rent or let a flat?',
    ['< 1 месяца / month', '1–6 месяцев / months', '6–12 месяцев / months', 'Давно или никогда / longer ago or never']);
  text(form, 'Что вы пытались сделать в приложении? / What were you trying to do?', true);
  text(form, 'Где вы остановились или запутались? / Where did you stop or get confused?', true);
  form.addScaleItem()
    .setTitle('Было ли понятно, сколько жильё стоит в месяц? / Was the monthly cost clear?')
    .setBounds(1, 5).setLabels('нет / no', 'да / yes').setRequired(true);
  text(form, 'Что вы сделали в прошлый раз, чтобы узнать полную стоимость? / Last time, how did you find out the full cost?', false);
  choice(form, 'Откуда вы узнали о Turaq? / How did you hear about Turaq?',
    ['Ссылка от знакомого / a shared link', 'Чат или соцсеть / chat or social', 'От команды / from the team', 'Другое / other']);
  choice(form, 'Готовы на 15-минутный разговор? Контакт передайте команде лично. / Would you take a 15-minute call?',
    ['Да / yes', 'Нет / no']);

  Logger.log('Edit: ' + form.getEditUrl());
  Logger.log('Share: ' + form.getPublishedUrl());
}

function choice(form, title, options) {
  form.addMultipleChoiceItem().setTitle(title).setChoiceValues(options).setRequired(true);
}

function text(form, title, required) {
  form.addParagraphTextItem().setTitle(title).setRequired(required);
}
