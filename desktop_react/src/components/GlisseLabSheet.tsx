import { useEffect, useRef, useState, type CSSProperties } from "react";
import {
  Activity, Check, ChevronDown, CircleHelp, Copy, MoreHorizontal, Palette,
  Play, Search, Settings2, SlidersHorizontal, Sparkles, X,
} from "lucide-react";
import {
  Button, Checkbox, Combobox, ContextMenu, Dialog, Glass, Menu, Modal,
  Progress, RadioGroup, SearchField, SegmentedControl, Select, Sheet,
  Spinner, Stepper, Switch, TabBar, Toolbar, ToolbarTitle,
} from "glisse";
import { useApp } from "../app/AppContext";
import { AppSlider } from "./ui";

type LabTab = "controls" | "surfaces" | "overlays";

export function GlisseLabSheet({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const { settings } = useApp();
  const [tab, setTab] = useState<LabTab>("controls");
  const [switchOn, setSwitchOn] = useState(true);
  const [checkOn, setCheckOn] = useState(true);
  const [sliderValue, setSliderValue] = useState(64);
  const [segment, setSegment] = useState("glass");
  const [tabChoice, setTabChoice] = useState("player");
  const [selectChoice, setSelectChoice] = useState("regular");
  const [comboChoice, setComboChoice] = useState<string | null>("Liquid Glass");
  const [search, setSearch] = useState("");
  const [stepperValue, setStepperValue] = useState(3);
  const [radioChoice, setRadioChoice] = useState("auto");
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(68);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [message, setMessage] = useState("کنترل‌ها آمادهٔ آزمایش هستند.");
  const actionTimer = useRef<number | null>(null);

  useEffect(() => () => {
    if (actionTimer.current !== null) window.clearTimeout(actionTimer.current);
  }, []);

  const runSampleAction = () => {
    if (actionTimer.current !== null) window.clearTimeout(actionTimer.current);
    setBusy(true);
    setMessage("Glisse Button در حال اجرای عملیات نمونه است…");
    actionTimer.current = window.setTimeout(() => {
      actionTimer.current = null;
      setBusy(false);
      setProgress((value) => value >= 100 ? 16 : Math.min(100, value + 16));
      setMessage("عملیات نمونه با موفقیت تمام شد.");
    }, 850);
  };

  const resetDemo = () => {
    if (actionTimer.current !== null) window.clearTimeout(actionTimer.current);
    actionTimer.current = null;
    setSwitchOn(true);
    setCheckOn(true);
    setSliderValue(64);
    setSegment("glass");
    setTabChoice("player");
    setSelectChoice("regular");
    setComboChoice("Liquid Glass");
    setSearch("");
    setStepperValue(3);
    setRadioChoice("auto");
    setProgress(68);
    setBusy(false);
    setMessage("نمونه‌ها به حالت اولیه برگشتند.");
  };

  return <Sheet
    aria-label="Glisse component playground"
    title="Glisse Playground"
    open={open}
    onOpenChange={onOpenChange}
    closeButton
    snapPoints={[0.78, 0.94]}
    fadeFromIndex={0}
    action={<Button size="sm" onClick={resetDemo}>Reset demo</Button>}
  >
    <div className="glisse-lab-content">
      <Toolbar aria-label="Glisse playground toolbar" items={[
        [
          { label: "Controls", icon: <SlidersHorizontal />, onSelect: () => setTab("controls"), pressed: tab === "controls" },
          { label: "Surfaces", icon: <Palette />, onSelect: () => setTab("surfaces"), pressed: tab === "surfaces" },
          { label: "Overlays", icon: <Copy />, onSelect: () => setTab("overlays"), pressed: tab === "overlays" },
        ],
        "spacer",
        <ToolbarTitle title="Component lab" subtitle="Interactive examples · Glisse 1.0.2" />,
        <Menu aria-label="Playground actions" icon={<MoreHorizontal />} items={[
          { label: "Reset all examples", icon: <X />, onSelect: resetDemo },
          "separator",
          { label: "About Glisse components", icon: <CircleHelp />, onSelect: () => setModalOpen(true) },
        ]} />,
      ]} />

      <TabBar
        aria-label="Playground sections"
        value={tab}
        onValueChange={(value) => setTab(value as LabTab)}
        items={[
          { value: "controls", label: "Controls", icon: <SlidersHorizontal /> },
          { value: "surfaces", label: "Glass & menus", icon: <Sparkles /> },
          { value: "overlays", label: "Dialogs & sheets", icon: <Copy /> },
        ]}
      />

      {tab === "controls" && <div className="glisse-lab-grid">
        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Buttons</strong><small>Primary, glass, destructive and loading states</small></div><Activity size={17}/></div>
          <div className="glisse-lab-row">
            <Button variant="filled" icon={<Play />} onClick={runSampleAction} loading={busy}>Run sample</Button>
            <Button icon={<Settings2 />} onClick={() => setMessage("Glass button pressed.")}>Glass</Button>
            <Button destructive onClick={() => setMessage("حالت destructive فقط نمایشی است.")}>Destructive</Button>
          </div>
          <p className="glisse-lab-note">{message}</p>
        </section>

        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Switch & checkbox</strong><small>Switch روشن سبز و خاموش خاکستری</small></div><Check size={17}/></div>
          <label className="glisse-lab-setting"><span><b>Enable feature</b><small>Glisse Switch</small></span><Switch aria-label="Enable feature" checked={switchOn} onCheckedChange={setSwitchOn}/></label>
          <label className="glisse-lab-setting"><span><b>Remember choice</b><small>Glisse Checkbox</small></span><Checkbox checked={checkOn} onCheckedChange={setCheckOn}/></label>
        </section>

        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Slider</strong><small>Drag the thumb left and right</small></div><span className="glisse-lab-value">{sliderValue}%</span></div>
          <AppSlider aria-label="Glisse playground slider" min={0} max={100} value={sliderValue} onValueChange={setSliderValue}/>
          <div className="glisse-lab-row glisse-lab-between"><span>0</span><span>100</span></div>
        </section>

        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Segmented control</strong><small>A few choices, one selected</small></div><ChevronDown size={17}/></div>
          <SegmentedControl aria-label="Glass style sample" value={segment} onValueChange={setSegment} items={[
            { value: "glass", label: "Glass" }, { value: "clear", label: "Clear" }, { value: "solid", label: "Solid" },
          ]}/>
          <div className="glisse-lab-row glisse-lab-tab-sample">
            <TabBar aria-label="Mini navigation sample" value={tabChoice} onValueChange={setTabChoice} items={[
              { value: "player", label: "Player", icon: <Play/> }, { value: "visual", label: "Visual", icon: <Activity/> },
            ]}/>
          </div>
        </section>

        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Select & Combobox</strong><small>Native choice and type-to-filter picker</small></div><Search size={17}/></div>
          <Select aria-label="Glass variant sample" value={selectChoice} onValueChange={setSelectChoice} items={[
            { value: "regular", label: "Regular" }, { value: "clear", label: "Clear" },
          ]}/>
          <Combobox aria-label="Component picker" placeholder="Search a component…" value={comboChoice} onValueChange={setComboChoice} items={[
            { value: "Liquid Glass" }, { value: "Button" }, { value: "Switch" }, { value: "Slider" }, { value: "SearchField" },
            { value: "SegmentedControl" }, { value: "TabBar" }, { value: "Toolbar" }, { value: "Sheet" },
          ]} empty="No component found"/>
        </section>

        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>SearchField</strong><small>Search control with native clear affordance</small></div><Search size={17}/></div>
          <SearchField aria-label="Search the component lab" placeholder="Search in this playground…" value={search} onValueChange={setSearch}/>
          <p className="glisse-lab-note">{search ? `جست‌وجو: ${search}` : "عبارت جست‌وجو را وارد کن."}</p>
        </section>

        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>RadioGroup & Stepper</strong><small>Compact options and numeric steps</small></div><Settings2 size={17}/></div>
          <RadioGroup aria-label="Visualizer preference" orientation="horizontal" value={radioChoice} onValueChange={setRadioChoice} items={[
            { value: "auto", label: "Auto" }, { value: "manual", label: "Manual" },
          ]}/>
          <div className="glisse-lab-row glisse-lab-stepper"><Stepper aria-label="Sample quantity" min={0} max={10} value={stepperValue} onValueChange={setStepperValue}/><b>{stepperValue}</b></div>
        </section>

        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Progress & Spinner</strong><small>Determinate and indeterminate states</small></div><Spinner aria-label="Sample activity" size="sm"/></div>
          <Progress aria-label="Sample progress" value={progress} max={100}/>
          <div className="glisse-lab-row glisse-lab-between"><span>{progress}% completed</span><Button size="sm" onClick={() => setProgress((value) => value >= 100 ? 0 : Math.min(100, value + 10))}>Advance</Button></div>
        </section>
      </div>}

      {tab === "surfaces" && <div className="glisse-lab-grid">
        <section className="glisse-lab-card glisse-lab-wide">
          <div className="glisse-lab-card-head"><div><strong>Interactive Glass</strong><small>Move or drag over the glass to feel its material response</small></div><Sparkles size={18}/></div>
          <div className="glisse-material-stage">
            <div className="glisse-material-backdrop" data-glisse-backdrop="">
              <span className="glisse-orb glisse-orb-one"/><span className="glisse-orb glisse-orb-two"/><span className="glisse-orb glisse-orb-three"/>
            </div>
            <Glass className="glisse-material-card" interactive variant={settings.glass_variant} style={{ borderRadius: 28, padding: 24, "--lg-press-stretch": settings.glass_press_stretch } as CSSProperties}>
              <Sparkles size={28}/><strong>Liquid Glass</strong><span>این سطح را بگیر و بکش. متریال باید زیر اشاره‌گر واکنش نشان دهد.</span>
            </Glass>
          </div>
          <p className="glisse-lab-note">Press stretch: {settings.glass_press_stretch === "normal" ? "فعال برای سطوح شیشه‌ای" : "غیرفعال"}. دکمه‌ها برای جلوگیری از جابه‌جایی ناخواسته مستقل تنظیم شده‌اند.</p>
        </section>
        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Menu</strong><small>Grows out of its trigger</small></div><MoreHorizontal size={17}/></div>
          <div className="glisse-lab-row"><Menu aria-label="Sample actions menu" items={[
            { label: "Play sample", icon: <Play />, onSelect: () => setMessage("Play sample selected") },
            { label: "Component details", icon: <CircleHelp />, onSelect: () => setModalOpen(true) },
            "separator",
            { label: "Reset playground", icon: <X />, onSelect: resetDemo },
          ]}/><span className="glisse-lab-note">منو را باز کن و یکی از گزینه‌ها را انتخاب کن.</span></div>
        </section>
        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>ContextMenu</strong><small>Right-click the sample surface</small></div><MoreHorizontal size={17}/></div>
          <ContextMenu aria-label="Artwork sample context menu" items={[
            { label: "Mark as favourite", onSelect: () => setMessage("نمونه به علاقه‌مندی‌ها اضافه شد.") },
            { label: "Show details", onSelect: () => setModalOpen(true) },
          ]}>
            <div className="glisse-context-target"><Palette size={22}/><span>Right-click here</span></div>
          </ContextMenu>
        </section>
      </div>}

      {tab === "overlays" && <div className="glisse-lab-grid">
        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Dialog</strong><small>One question or confirmation</small></div><CircleHelp size={17}/></div>
          <p className="glisse-lab-note">برای سؤال کوتاه یا تأیید یک عملیات از Dialog استفاده می‌شود.</p>
          <Button onClick={() => setDialogOpen(true)}>Open Dialog</Button>
        </section>
        <section className="glisse-lab-card">
          <div className="glisse-lab-card-head"><div><strong>Modal</strong><small>Panel or form with a clear title and footer</small></div><Copy size={17}/></div>
          <p className="glisse-lab-note">Modal برای پنل‌های بزرگ‌تر و فرم‌های تنظیمات مناسب است.</p>
          <Button onClick={() => setModalOpen(true)}>Open Modal</Button>
        </section>
        <section className="glisse-lab-card glisse-lab-wide">
          <div className="glisse-lab-card-head"><div><strong>Sheet</strong><small>This component playground itself is a draggable sheet</small></div><Activity size={17}/></div>
          <p className="glisse-lab-note">پنل فعلی را از دستگیرهٔ بالایی بگیر و بین ارتفاع‌های مختلف جابه‌جا کن یا به پایین بکش تا بسته شود.</p>
          <Progress aria-label="Current sample progress" value={progress} max={100}/>
        </section>
      </div>}
    </div>

    <Dialog
      open={dialogOpen}
      onOpenChange={setDialogOpen}
      title="Run this sample action?"
      description="این پنجره فقط رفتار Dialog را نمایش می‌دهد و تغییری در تنظیمات واقعی Audio Hub ایجاد نمی‌کند."
      actions={<><Button onClick={() => setDialogOpen(false)}>Cancel</Button><Button variant="filled" onClick={() => { setDialogOpen(false); setMessage("Dialog action confirmed."); }}>Confirm</Button></>}
    />

    <Modal
      open={modalOpen}
      onOpenChange={setModalOpen}
      title="Glisse components"
      size="md"
      footer={<Button variant="filled" onClick={() => setModalOpen(false)}>Done</Button>}
    >
      <div className="glisse-modal-copy">
        <p>Glisse یک مجموعه کامپوننت Liquid Glass است. هر کنترل state و رویداد مختص خودش را دارد؛ این نمونه‌ها با state کنترل‌شده پیاده شده‌اند.</p>
        <p>تنظیمات متریال در تب Liquid Glass روی سطوح برنامه اعمال می‌شوند. دکمه‌ها کشسانی جداگانه دارند تا هنگام فشردن پرش نکنند.</p>
      </div>
    </Modal>
  </Sheet>;
}
