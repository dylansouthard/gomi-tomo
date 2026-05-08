const CITY_CALENDAR_BASE =
  "https://www.nishi.or.jp/homepage/gomicalendar/calendar.html?date=2026-5&id=";

const WEEKDAYS = {
  0: { short: "Sun", long: "Sunday", jaShort: "日", jaLong: "日曜日" },
  1: { short: "Mon", long: "Monday", jaShort: "月", jaLong: "月曜日" },
  2: { short: "Tue", long: "Tuesday", jaShort: "火", jaLong: "火曜日" },
  3: { short: "Wed", long: "Wednesday", jaShort: "水", jaLong: "水曜日" },
  4: { short: "Thu", long: "Thursday", jaShort: "木", jaLong: "木曜日" },
  5: { short: "Fri", long: "Friday", jaShort: "金", jaLong: "金曜日" },
  6: { short: "Sat", long: "Saturday", jaShort: "土", jaLong: "土曜日" },
};

const ORDINALS_EN = {
  1: "1st",
  2: "2nd",
  3: "3rd",
  4: "4th",
  5: "5th",
};

const UI_TEXT = {
  en: {
    allCategories: "All Categories",
    appEyebrow: "Nishinomiya",
    appTitle: "Garbage Collection",
    areaCount: (count) => `${count} areas`,
    clearSearch: "Clear search",
    cityCalendar: "City calendar",
    closeDetails: "Close details",
    collectionSummaryLabel: "Collection summary",
    defaultResults: "Showing first 40 areas",
    detailLink: "Official sorting details",
    detailLinkAria: (name) => `Open official sorting details for ${name}`,
    detailsButton: "Details",
    documentLang: "en",
    documentTitle: "Gomi Tomo Schedule Tester",
    emptyEyebrow: "Select Area",
    emptyHeading: "Choose a town to view collection days.",
    fullSchedule: "Full collection schedule",
    idLabel: "ID",
    itemTypes: "Accepted items",
    illustrationLabel: "Image",
    languageToggle: "日本語",
    mobileMainLabel: "Mobile home prototype",
    mobileTodayTitle: "Today's garbage",
    noUpcoming: "No scheduled pickups in the next week.",
    upcoming: "Upcoming",
    languageToggleLabel: "Switch to Japanese",
    noPickup: "No pickup",
    noToday: "No scheduled collection today.",
    resultCount: (count) => `${count} match${count === 1 ? "" : "es"}`,
    searchLabel: "Area",
    searchPlaceholder: "Yasui-cho, 安井町, ヤスイチョウ, 340",
    searchSectionLabel: "Area search",
    selectedId: (id) => `Area ID ${id}`,
    designatedBag: "Designated garbage bag",
    tomorrow: "Tomorrow",
    dayAfterTomorrow: "Day after tomorrow",
    typeDetails: "Waste Type",
    collectionDays: "Collection days",
    thisWeek: "This Week",
    today: "Today",
    weekRange: (start, end) => `${start} - ${end}`,
  },
  ja: {
    allCategories: "全カテゴリ",
    appEyebrow: "西宮市",
    appTitle: "ごみ収集カレンダー",
    areaCount: (count) => `${count}地区`,
    clearSearch: "検索をクリア",
    cityCalendar: "市のカレンダー",
    closeDetails: "詳細を閉じる",
    collectionSummaryLabel: "収集予定の概要",
    defaultResults: "最初の40件を表示",
    detailLink: "分別の詳細（公式）",
    detailLinkAria: (name) => `${name}の分別詳細を開く`,
    detailsButton: "詳細",
    documentLang: "ja",
    documentTitle: "ごみとも スケジュール確認",
    emptyEyebrow: "地区を選択",
    emptyHeading: "町名を選ぶと収集日を確認できます。",
    fullSchedule: "収集スケジュール一覧",
    idLabel: "ID",
    itemTypes: "主な対象品目",
    illustrationLabel: "イラスト",
    languageToggle: "English",
    mobileMainLabel: "モバイルホーム試作",
    mobileTodayTitle: "本日のゴミ",
    noUpcoming: "今後7日間の収集予定はありません。",
    upcoming: "今後の予定",
    languageToggleLabel: "Switch to English",
    noPickup: "収集なし",
    noToday: "今日の収集予定はありません。",
    resultCount: (count) => `${count}件`,
    searchLabel: "地区",
    searchPlaceholder: "安井町、ヤスイチョウ、Yasui-cho、340",
    searchSectionLabel: "地区検索",
    selectedId: (id) => `地区ID ${id}`,
    designatedBag: "指定ごみ袋",
    tomorrow: "明日",
    dayAfterTomorrow: "明後日",
    typeDetails: "ごみの種類",
    collectionDays: "収集日",
    thisWeek: "今週",
    today: "今日",
    weekRange: (start, end) => `${start}〜${end}`,
  },
};

const TYPE_COLORS = {
  burnable: "green",
  cans_pet_bottles: "blue",
  glass_bottles: "blue",
  non_burnable: "coral",
  paper_clothing_resources: "amber",
  plastic_resource: "green",
};

let initialLanguage = "en";
try {
  const savedLanguage = window.localStorage.getItem("gomiTomoLanguage");
  if (savedLanguage in UI_TEXT) {
    initialLanguage = savedLanguage;
  }
} catch (error) {
  // Local files can be opened in privacy-restricted browser contexts.
}

const state = {
  areas: {},
  language: initialLanguage,
  schedules: {},
  wasteTypes: {},
  searchableAreas: [],
  selectedAreaId: null,
  openTypeId: null,
  modalReturnFocus: null,
};

const elements = {
  appEyebrow: document.querySelector("#app-eyebrow"),
  appTitle: document.querySelector("#app-title"),
  areaCount: document.querySelector("#area-count"),
  searchPane: document.querySelector(".search-pane"),
  languageToggle: document.querySelector("#language-toggle"),
  searchLabel: document.querySelector("#search-label"),
  searchInput: document.querySelector("#area-search"),
  clearSearch: document.querySelector("#clear-search"),
  resultMeta: document.querySelector("#result-meta"),
  resultList: document.querySelector("#area-results"),
  emptyState: document.querySelector("#empty-state"),
  emptyEyebrow: document.querySelector("#empty-eyebrow"),
  emptyHeading: document.querySelector("#empty-heading"),
  areaDetail: document.querySelector("#area-detail"),
  selectedId: document.querySelector("#selected-id"),
  selectedName: document.querySelector("#selected-name"),
  selectedReading: document.querySelector("#selected-reading"),
  cityCalendarLink: document.querySelector("#city-calendar-link"),
  summaryStack: document.querySelector(".summary-stack"),
  todayLabel: document.querySelector("#today-label"),
  todayHeading: document.querySelector("#today-heading"),
  todayPickups: document.querySelector("#today-pickups"),
  weekLabel: document.querySelector("#week-label"),
  weekHeading: document.querySelector("#week-heading"),
  weekGrid: document.querySelector("#week-grid"),
  fullLabel: document.querySelector("#full-label"),
  fullHeading: document.querySelector("#full-heading"),
  scheduleGrid: document.querySelector("#schedule-grid"),
  mobileHome: document.querySelector("#mobile-home"),
  mobileTodayLabel: document.querySelector("#mobile-today-label"),
  mobileTodayTitle: document.querySelector("#mobile-today-title"),
  mobileTodayDate: document.querySelector("#mobile-today-date"),
  mobileTodayPickups: document.querySelector("#mobile-today-pickups"),
  mobileUpcomingLabel: document.querySelector("#mobile-upcoming-label"),
  mobileUpcomingList: document.querySelector("#mobile-upcoming-list"),
  wasteModal: document.querySelector("#waste-modal"),
  modalBackdrop: document.querySelector("#modal-backdrop"),
  modalClose: document.querySelector("#modal-close"),
  modalEyebrow: document.querySelector("#modal-eyebrow"),
  modalTitle: document.querySelector("#modal-title"),
  modalSubtitle: document.querySelector("#modal-subtitle"),
  modalDaysLabel: document.querySelector("#modal-days-label"),
  modalDays: document.querySelector("#modal-days"),
  modalItemsLabel: document.querySelector("#modal-items-label"),
  modalItems: document.querySelector("#modal-items"),
  modalOfficialLink: document.querySelector("#modal-official-link"),
  areaResultTemplate: document.querySelector("#area-result-template"),
  scheduleCardTemplate: document.querySelector("#schedule-card-template"),
};

function getText() {
  return UI_TEXT[state.language];
}

function setLanguage(language) {
  state.language = language;
  try {
    window.localStorage.setItem("gomiTomoLanguage", language);
  } catch (error) {
    // Language persistence is nice to have, not required.
  }

  applyLanguage();
  if (state.selectedAreaId) {
    selectArea(state.selectedAreaId);
    return;
  }

  renderResults(searchAreas(elements.searchInput.value), elements.searchInput.value);
}

function applyLanguage() {
  const text = getText();
  document.documentElement.lang = text.documentLang;
  document.title = text.documentTitle;
  elements.searchPane.setAttribute("aria-label", text.searchSectionLabel);
  elements.summaryStack.setAttribute("aria-label", text.collectionSummaryLabel);
  elements.appEyebrow.textContent = text.appEyebrow;
  elements.appTitle.textContent = text.appTitle;
  elements.areaCount.textContent = text.areaCount(state.searchableAreas.length);
  elements.languageToggle.textContent = text.languageToggle;
  elements.languageToggle.setAttribute("aria-label", text.languageToggleLabel);
  elements.languageToggle.title = text.languageToggleLabel;
  elements.searchLabel.textContent = text.searchLabel;
  elements.searchInput.placeholder = text.searchPlaceholder;
  elements.clearSearch.setAttribute("aria-label", text.clearSearch);
  elements.clearSearch.title = text.clearSearch;
  elements.emptyEyebrow.textContent = text.emptyEyebrow;
  elements.emptyHeading.textContent = text.emptyHeading;
  elements.cityCalendarLink.textContent = text.cityCalendar;
  elements.todayLabel.textContent = text.today;
  elements.weekLabel.textContent = text.thisWeek;
  elements.fullLabel.textContent = text.allCategories;
  elements.fullHeading.textContent = text.fullSchedule;
  elements.mobileHome.setAttribute("aria-label", text.mobileMainLabel);
  elements.mobileTodayLabel.textContent = text.today;
  elements.mobileTodayTitle.textContent = text.mobileTodayTitle;
  elements.mobileUpcomingLabel.textContent = text.upcoming;
  elements.modalClose.setAttribute("aria-label", text.closeDetails);
  elements.modalClose.title = text.closeDetails;
  elements.modalEyebrow.textContent = text.typeDetails;
  elements.modalDaysLabel.textContent = text.collectionDays;
  elements.modalItemsLabel.textContent = text.itemTypes;
  if (state.openTypeId) {
    renderWasteModal(state.openTypeId);
  }
}

function loadData() {
  const staticData = window.GOMI_TOMO_DATA || {};
  const { areas, schedules, wasteTypes } = staticData;

  if (!areas || !schedules || !wasteTypes) {
    throw new Error("Static data files did not load.");
  }

  state.areas = areas;
  state.schedules = schedules;
  state.wasteTypes = wasteTypes;
  state.searchableAreas = Object.entries(areas)
    .map(([id, area]) => ({
      id,
      ...area,
      searchIndex: normalizeSearchText([
        id,
        area.displayName,
        area.searchName,
        area.searchKana,
        area.searchRomaji,
      ].join(" ")),
    }))
    .sort((a, b) => Number(a.id) - Number(b.id));
}

function normalizeSearchText(value) {
  const normalized = value
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[‐-‒–—―ー]/g, "-")
    .replace(/\s+/g, " ")
    .trim();

  return hiraganaToKatakana(normalized);
}

function hiraganaToKatakana(value) {
  return value.replace(/[ぁ-ゖ]/g, (char) =>
    String.fromCharCode(char.charCodeAt(0) + 0x60),
  );
}

function searchAreas(query) {
  const normalizedQuery = normalizeSearchText(query);
  if (!normalizedQuery) {
    return state.searchableAreas.slice(0, 40);
  }

  return state.searchableAreas
    .map((area) => {
      const exactId = area.id === normalizedQuery;
      const startsWith =
        normalizeSearchText(area.displayName).startsWith(normalizedQuery) ||
        normalizeSearchText(area.searchName || "").startsWith(normalizedQuery) ||
        normalizeSearchText(area.searchKana || "").startsWith(normalizedQuery) ||
        normalizeSearchText(area.searchRomaji || "").startsWith(normalizedQuery);
      const includes = area.searchIndex.includes(normalizedQuery);

      if (!exactId && !startsWith && !includes) {
        return null;
      }

      return {
        ...area,
        score: exactId ? 0 : startsWith ? 1 : 2,
      };
    })
    .filter(Boolean)
    .sort((a, b) => a.score - b.score || Number(a.id) - Number(b.id))
    .slice(0, 60);
}

function renderResults(areas, query) {
  const text = getText();
  elements.resultList.replaceChildren();
  const visibleCount = areas.length;
  const normalizedQuery = normalizeSearchText(query);
  elements.resultMeta.textContent = normalizedQuery
    ? text.resultCount(visibleCount)
    : text.defaultResults;

  const fragment = document.createDocumentFragment();
  areas.forEach((area) => {
    const item = elements.areaResultTemplate.content.cloneNode(true);
    const button = item.querySelector(".area-result");
    item.querySelector(".area-result__name").textContent = area.displayName;
    item.querySelector(".area-result__reading").textContent = [
      area.searchKana,
      area.searchRomaji,
      `${text.idLabel} ${area.id}`,
    ]
      .filter(Boolean)
      .join(" · ");

    button.dataset.areaId = area.id;
    button.classList.toggle("is-selected", area.id === state.selectedAreaId);
    button.addEventListener("click", () => selectArea(area.id));
    fragment.append(item);
  });

  elements.resultList.append(fragment);
}

function selectArea(areaId) {
  const area = state.areas[areaId];
  const schedule = state.schedules[areaId];
  if (!area || !schedule) {
    return;
  }

  state.selectedAreaId = areaId;
  window.history.replaceState(null, "", `#area=${areaId}`);

  elements.emptyState.classList.add("hidden");
  elements.areaDetail.classList.remove("hidden");
  elements.selectedId.textContent = getText().selectedId(areaId);
  elements.selectedName.textContent = area.displayName;
  elements.selectedReading.textContent = [area.searchKana, area.searchRomaji]
    .filter(Boolean)
    .join(" · ");
  elements.cityCalendarLink.href = `${CITY_CALENDAR_BASE}${encodeURIComponent(areaId)}`;

  renderMobileHome(schedule);
  renderDateSummaries(schedule);
  renderScheduleCards(schedule);
  renderResults(searchAreas(elements.searchInput.value), elements.searchInput.value);
}

function renderMobileHome(schedule) {
  const today = getTodayInJapan();
  elements.mobileTodayDate.textContent = formatDateLabel(today);
  renderMobileTodayPickups(schedule, today);
  renderMobileUpcoming(schedule, today);
}

function renderMobileTodayPickups(schedule, today) {
  const pickups = getPickupsForDate(schedule, today);
  elements.mobileTodayPickups.replaceChildren();

  if (!pickups.length) {
    const empty = document.createElement("p");
    empty.className = "mobile-empty-note";
    empty.textContent = getText().noToday;
    elements.mobileTodayPickups.append(empty);
    return;
  }

  elements.mobileTodayPickups.append(...pickups.map(createMobileTodayPickup));
}

function createMobileTodayPickup(pickup) {
  const text = getText();
  const button = document.createElement("button");
  const name = document.createElement("span");
  const illustration = document.createElement("span");
  const knot = document.createElement("span");
  const label = document.createElement("span");
  const bagHint = document.createElement("span");
  const bagImage = document.createElement("span");
  const bagText = document.createElement("span");

  button.type = "button";
  button.className = `mobile-trash-focus mobile-trash-focus--${pickup.color}`;
  button.setAttribute("aria-label", text.detailLinkAria(getPickupDisplayName(pickup)));
  button.addEventListener("click", () => openWasteDetails(pickup.typeId, button));

  name.className = "mobile-trash-name";
  name.textContent = getPickupDisplayName(pickup);

  illustration.className = "mobile-bag-illustration";
  illustration.setAttribute("aria-hidden", "true");
  knot.className = "mobile-bag-knot";
  label.className = "mobile-bag-label";
  label.textContent = text.illustrationLabel;
  illustration.append(knot, label);

  bagHint.className = "mobile-bag-hint";
  bagImage.className = "mobile-bag-swatch";
  bagText.textContent = text.designatedBag;
  bagHint.append(bagText, bagImage);

  button.append(name, illustration, bagHint);
  return button;
}

function renderMobileUpcoming(schedule, today) {
  const upcomingDays = getUpcomingPickupDays(schedule, today, 7).slice(0, 4);
  elements.mobileUpcomingList.replaceChildren();

  if (!upcomingDays.length) {
    const empty = document.createElement("p");
    empty.className = "mobile-empty-note";
    empty.textContent = getText().noUpcoming;
    elements.mobileUpcomingList.append(empty);
    return;
  }

  elements.mobileUpcomingList.append(...upcomingDays.map(createMobileUpcomingRow));
}

function createMobileUpcomingRow(dayGroup) {
  const row = document.createElement("article");
  const dateBlock = document.createElement("div");
  const relativeDate = document.createElement("strong");
  const date = document.createElement("span");
  const pickups = document.createElement("div");

  row.className = "mobile-upcoming-row";
  dateBlock.className = "mobile-upcoming-date";
  pickups.className = "mobile-upcoming-pickups";
  relativeDate.textContent = formatMobileRelativeDate(dayGroup);
  date.textContent = formatShortDateLabel(dayGroup.dateInfo);

  dayGroup.pickups.forEach((pickup) => {
    pickups.append(createMobileUpcomingPickup(pickup));
  });

  dateBlock.append(relativeDate, date);
  row.append(dateBlock, pickups);
  return row;
}

function createMobileUpcomingPickup(pickup) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `mobile-upcoming-pickup mobile-upcoming-pickup--${pickup.color}`;
  button.textContent = getPickupDisplayName(pickup);
  button.setAttribute("aria-label", getText().detailLinkAria(button.textContent));
  button.addEventListener("click", () => openWasteDetails(pickup.typeId, button));
  return button;
}

function renderDateSummaries(schedule) {
  const text = getText();
  const today = getTodayInJapan();
  const weekDates = getWeekDates(today);
  const weekStart = weekDates[0];
  const weekEnd = weekDates[6];

  elements.todayHeading.textContent = formatDateLabel(today);
  elements.weekHeading.textContent = text.weekRange(
    formatShortDateLabel(weekStart),
    formatShortDateLabel(weekEnd),
  );
  renderTodayPickups(schedule, today);
  renderWeekGrid(schedule, weekDates, today);
}

function renderTodayPickups(schedule, today) {
  const pickups = getPickupsForDate(schedule, today);
  elements.todayPickups.replaceChildren();

  if (!pickups.length) {
    const empty = document.createElement("p");
    empty.className = "empty-note";
    empty.textContent = getText().noToday;
    elements.todayPickups.append(empty);
    return;
  }

  elements.todayPickups.append(...pickups.map(createPickupPill));
}

function renderWeekGrid(schedule, weekDates, today) {
  elements.weekGrid.replaceChildren();
  const fragment = document.createDocumentFragment();

  weekDates.forEach((dateInfo) => {
    const dayCard = document.createElement("section");
    const pickups = getPickupsForDate(schedule, dateInfo);
    dayCard.className = "week-day";
    dayCard.classList.toggle("is-today", dateInfo.iso === today.iso);

    const heading = document.createElement("h4");
    const date = document.createElement("p");
    const pickupList = document.createElement("div");
    heading.textContent = formatWeekdayLabel(dateInfo.weekday);
    date.textContent = formatShortDateLabel(dateInfo);
    pickupList.className = "pickup-list pickup-list--compact";

    if (pickups.length) {
      pickupList.append(...pickups.map(createPickupPill));
    } else {
      const empty = document.createElement("p");
      empty.className = "empty-note";
      empty.textContent = getText().noPickup;
      pickupList.append(empty);
    }

    dayCard.append(heading, date, pickupList);
    fragment.append(dayCard);
  });

  elements.weekGrid.append(fragment);
}

function renderScheduleCards(schedule) {
  elements.scheduleGrid.replaceChildren();
  const fragment = document.createDocumentFragment();

  Object.entries(state.wasteTypes).forEach(([typeId, wasteType]) => {
    const scheduleEntry = schedule[typeId];
    if (!scheduleEntry) {
      return;
    }

    const card = elements.scheduleCardTemplate.content.cloneNode(true);
    card.querySelector(".schedule-card__eng").textContent =
      wasteType.displayNameEng || typeId;
    card.querySelector(".schedule-card__name").textContent = wasteType.displayName;
    card.querySelector(".schedule-card__raw").textContent = scheduleEntry.raw;
    card.querySelector(".schedule-card__days").append(
      ...formatCollectionDays(scheduleEntry).map(createDayChip),
    );

    const itemList = card.querySelector(".item-list");
    const items = wasteType.itemTypes || [];
    itemList.append(...items.map(createItemRow));

    const detailButton = card.querySelector(".detail-link");
    const detailName =
      state.language === "ja"
        ? wasteType.displayName || wasteType.displayNameEng
        : wasteType.displayNameEng || wasteType.displayName;
    detailButton.textContent = getText().detailsButton;
    detailButton.setAttribute(
      "aria-label",
      getText().detailLinkAria(detailName),
    );
    detailButton.addEventListener("click", () => openWasteDetails(typeId, detailButton));

    fragment.append(card);
  });

  elements.scheduleGrid.append(fragment);
}

function createDayChip(label) {
  const chip = document.createElement("span");
  chip.className = "day-chip";
  chip.textContent = label;
  return chip;
}

function createPickupPill(pickup) {
  const pill = document.createElement("button");
  pill.type = "button";
  pill.className = `pickup-pill pickup-pill--${pickup.color}`;
  pill.textContent = getPickupDisplayName(pickup);
  pill.title = pickup.displayName;
  pill.setAttribute("aria-label", getText().detailLinkAria(pill.textContent));
  pill.addEventListener("click", () => openWasteDetails(pickup.typeId, pill));
  return pill;
}

function openWasteDetails(typeId, returnFocusElement) {
  if (!state.wasteTypes[typeId]) {
    return;
  }

  state.openTypeId = typeId;
  state.modalReturnFocus = returnFocusElement || document.activeElement;
  renderWasteModal(typeId);
  elements.wasteModal.classList.remove("hidden");
  document.body.classList.add("modal-open");
  elements.modalClose.focus();
}

function closeWasteDetails() {
  elements.wasteModal.classList.add("hidden");
  document.body.classList.remove("modal-open");
  state.openTypeId = null;

  if (state.modalReturnFocus && "focus" in state.modalReturnFocus) {
    state.modalReturnFocus.focus();
  }
  state.modalReturnFocus = null;
}

function renderWasteModal(typeId) {
  const wasteType = state.wasteTypes[typeId];
  const areaSchedule = state.schedules[state.selectedAreaId] || {};
  const scheduleEntry = areaSchedule[typeId];
  const text = getText();
  if (!wasteType) {
    return;
  }

  const primaryName =
    state.language === "ja"
      ? wasteType.displayName || wasteType.displayNameEng
      : wasteType.displayNameEng || wasteType.displayName;
  const secondaryName =
    state.language === "ja"
      ? wasteType.displayNameEng
      : wasteType.displayName;

  elements.modalEyebrow.textContent = text.typeDetails;
  elements.modalTitle.textContent = primaryName;
  elements.modalSubtitle.textContent = secondaryName || "";
  elements.modalDaysLabel.textContent = text.collectionDays;
  elements.modalDays.replaceChildren(
    ...formatCollectionDays(scheduleEntry).map(createDayChip),
  );
  elements.modalItemsLabel.textContent = text.itemTypes;
  elements.modalItems.replaceChildren(...(wasteType.itemTypes || []).map(createItemRow));
  elements.modalOfficialLink.href = wasteType.url;
  elements.modalOfficialLink.textContent = text.detailLink;
  elements.modalOfficialLink.setAttribute(
    "aria-label",
    text.detailLinkAria(primaryName),
  );
}

function createItemRow(item) {
  const row = document.createElement("li");
  const name = document.createElement("span");
  const englishName = document.createElement("span");
  name.className = "item-name";
  englishName.className = "item-eng";
  name.textContent = item.displayName || "";
  englishName.textContent = item.displayNameEng || "";
  row.append(name, englishName);
  return row;
}

function formatCollectionDays(scheduleEntry) {
  if (!scheduleEntry) {
    return [];
  }

  if (scheduleEntry.frequency === "weekly") {
    return scheduleEntry.day.map((day) =>
      state.language === "ja"
        ? `毎週${WEEKDAYS[day].jaLong}`
        : `Every ${WEEKDAYS[day].long}`,
    );
  }

  if (state.language === "ja") {
    const weekLabels = (scheduleEntry.weeks || [])
      .map((week) => `第${week}`)
      .join("・");
    return scheduleEntry.day.map((day) => `${weekLabels}${WEEKDAYS[day].jaLong}`);
  }

  const weekLabels = (scheduleEntry.weeks || [])
    .map((week) => ORDINALS_EN[week] || `${week}th`)
    .join(" & ");

  return scheduleEntry.day.map((day) => `${weekLabels} ${WEEKDAYS[day].long}`);
}

function getPickupsForDate(schedule, dateInfo) {
  return Object.entries(state.wasteTypes)
    .filter(([typeId]) => isPickupOnDate(schedule[typeId], dateInfo))
    .map(([typeId, wasteType]) => ({
      typeId,
      color: TYPE_COLORS[typeId] || "green",
      displayName: wasteType.displayName,
      displayNameEng: wasteType.displayNameEng,
    }));
}

function getPickupDisplayName(pickup) {
  return state.language === "ja"
    ? pickup.displayName || pickup.displayNameEng
    : pickup.displayNameEng || pickup.displayName;
}

function getUpcomingPickupDays(schedule, today, dayCount) {
  const groups = [];
  for (let offset = 1; offset <= dayCount; offset += 1) {
    const dateInfo = addDays(today, offset);
    const pickups = getPickupsForDate(schedule, dateInfo);
    if (pickups.length) {
      groups.push({ dateInfo, offset, pickups });
    }
  }
  return groups;
}

function addDays(dateInfo, offset) {
  const date = new Date(Date.UTC(dateInfo.year, dateInfo.month - 1, dateInfo.day));
  date.setUTCDate(date.getUTCDate() + offset);
  return makeDateInfo(
    date.getUTCFullYear(),
    date.getUTCMonth() + 1,
    date.getUTCDate(),
  );
}

function formatMobileRelativeDate(dayGroup) {
  const text = getText();
  if (dayGroup.offset === 1) {
    return text.tomorrow;
  }
  if (dayGroup.offset === 2) {
    return text.dayAfterTomorrow;
  }
  return formatWeekdayLabel(dayGroup.dateInfo.weekday);
}

function isPickupOnDate(scheduleEntry, dateInfo) {
  if (!scheduleEntry || !scheduleEntry.day.includes(dateInfo.weekday)) {
    return false;
  }

  if (scheduleEntry.frequency === "weekly") {
    return true;
  }

  return (scheduleEntry.weeks || []).includes(dateInfo.nthWeekday);
}

function getTodayInJapan() {
  const parts = new Intl.DateTimeFormat("en-CA", {
    day: "2-digit",
    month: "2-digit",
    timeZone: "Asia/Tokyo",
    year: "numeric",
  }).formatToParts(new Date());
  const valueFor = (type) => Number(parts.find((part) => part.type === type).value);

  return makeDateInfo(valueFor("year"), valueFor("month"), valueFor("day"));
}

function getWeekDates(today) {
  const startDate = new Date(Date.UTC(today.year, today.month - 1, today.day));
  startDate.setUTCDate(startDate.getUTCDate() - today.weekday);

  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(startDate);
    date.setUTCDate(startDate.getUTCDate() + index);
    return makeDateInfo(
      date.getUTCFullYear(),
      date.getUTCMonth() + 1,
      date.getUTCDate(),
    );
  });
}

function makeDateInfo(year, month, day) {
  const date = new Date(Date.UTC(year, month - 1, day));
  return {
    date,
    day,
    iso: [
      year,
      String(month).padStart(2, "0"),
      String(day).padStart(2, "0"),
    ].join("-"),
    month,
    nthWeekday: Math.floor((day - 1) / 7) + 1,
    weekday: date.getUTCDay(),
    year,
  };
}

function formatDateLabel(dateInfo) {
  if (state.language === "ja") {
    return `${dateInfo.month}月${dateInfo.day}日（${WEEKDAYS[dateInfo.weekday].jaShort}）`;
  }

  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
    weekday: "long",
  }).format(dateInfo.date);
}

function formatShortDateLabel(dateInfo) {
  if (state.language === "ja") {
    return `${dateInfo.month}月${dateInfo.day}日`;
  }

  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  }).format(dateInfo.date);
}

function formatWeekdayLabel(weekday) {
  return state.language === "ja" ? WEEKDAYS[weekday].jaLong : WEEKDAYS[weekday].long;
}

function getInitialAreaId() {
  const hashParams = new URLSearchParams(window.location.hash.slice(1));
  const areaId = hashParams.get("area");
  if (areaId && state.areas[areaId]) {
    return areaId;
  }
  return "340" in state.areas ? "340" : Object.keys(state.areas)[0];
}

function bindEvents() {
  elements.languageToggle.addEventListener("click", () => {
    setLanguage(state.language === "en" ? "ja" : "en");
  });

  elements.modalClose.addEventListener("click", closeWasteDetails);
  elements.modalBackdrop.addEventListener("click", closeWasteDetails);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !elements.wasteModal.classList.contains("hidden")) {
      closeWasteDetails();
    }
  });

  elements.searchInput.addEventListener("input", () => {
    renderResults(searchAreas(elements.searchInput.value), elements.searchInput.value);
  });

  elements.clearSearch.addEventListener("click", () => {
    elements.searchInput.value = "";
    elements.searchInput.focus();
    renderResults(searchAreas(""), "");
  });
}

function init() {
  try {
    loadData();
    bindEvents();
    applyLanguage();
    renderResults(searchAreas(""), "");
    selectArea(getInitialAreaId());
  } catch (error) {
    elements.areaCount.textContent = "Load error";
    elements.resultMeta.textContent = error.message;
    console.error(error);
  }
}

init();
