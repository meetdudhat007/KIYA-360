"use client";

// A workspace (frappe/public/js/frappe/views/workspace): the module sidebar
// on the left and the page of number cards, charts, shortcuts and link
// cards, laid out by the old site's desk.py and dashboards.py (core/desk.py).

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { formatCurrency } from "@/lib/frappe";
import { Page, useCrumbs } from "./desk";
import { Icon } from "./icon";

type DeskLink = { label: string; doctype: string; route: string };
type Chart = { name: string; type: string; color: string; currency: string | null; labels: string[]; values: number[] };
type Card = { name: string; value: number; color: string; currency: string | null };
export type Workspace = {
  label: string;
  icon: string;
  shortcuts: DeskLink[];
  cards: { label: string; links: DeskLink[] }[];
  number_cards?: Card[];
  charts?: Chart[];
};

export const slug = (label: string) => label.toLowerCase().replace(/\s+/g, "-");

export function useWorkspaces(current?: string) {
  const [pages, setPages] = useState<Workspace[] | null>(null);
  useEffect(() => {
    api<{ workspaces: Workspace[] }>(`desk${current ? `?workspace=${encodeURIComponent(current)}` : ""}`)
      .then((data) => setPages(data.workspaces))
      .catch(() => setPages([]));
  }, [current]);
  return pages;
}

export function DeskSidebar({ pages, selected }: { pages: Workspace[]; selected?: string }) {
  const [collapsed, setCollapsed] = useState(false);
  return (
    <div className="list-sidebar overlay-sidebar hidden-xs hidden-sm">
      <div className="desk-sidebar list-unstyled sidebar-menu">
        <div className="standard-sidebar-section nested-container" data-title="Public">
          <button className="btn-reset standard-sidebar-label" aria-label="Toggle Section: Public" aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}>
            <span><Icon name={collapsed ? "es-line-right-chevron" : "es-line-down"} size="xs" /></span>
            <span className="section-title">Public</span>
          </button>
          {pages.map((page) => (
            <div key={page.label} className={`sidebar-item-container${collapsed ? " hidden" : ""}`} item-name={page.label} item-public="1">
              <div className={`desk-sidebar-item standard-sidebar-item${page.label === selected ? " selected" : ""}`}>
                <Link href={page.label === "KNIT 360" ? "/" : `/workspace/${slug(page.label)}`} className="item-anchor block-click" title={page.label}>
                  <span className="sidebar-item-icon" data-item-icon={page.icon}>
                    <Icon name={page.icon} size="md" />
                  </span>
                  <span className="sidebar-item-label">{page.label}</span>
                </Link>
                <div className="sidebar-item-control" />
              </div>
              <div className="sidebar-child-item nested-container" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// Block widths as editor.js gives them (blocks/block.js set_col_class).
function col(width: number) {
  if (width >= 7) return `col-xs-${width}`;
  if (width >= 5) return `col-xs-12 col-sm-${width}`;
  if (width === 4) return "col-xs-12 col-sm-6 col-md-4";
  return `col-xs-12 col-sm-6 col-md-4 col-lg-${width}`;
}

function Block({ width, children }: { width: number; children: React.ReactNode }) {
  return (
    <div className={`ce-block ${col(width)}`}>
      <div className="ce-block__content">{children}</div>
    </div>
  );
}

function Header({ text }: { text: string }) {
  return (
    <Block width={12}>
      <div className="widget header">
        <div className="ce-header">
          <span className="h4"><b>{text}</b></span>
        </div>
      </div>
    </Block>
  );
}

function Widget({ name, kind, title, children }: { name: string; kind: string; title: React.ReactNode; children?: React.ReactNode }) {
  return (
    <div className={`widget ${kind}`} data-widget-name={name}>
      <div className="widget-head">
        <div className="widget-label">
          <div className="widget-title">{title}</div>
          <div className="widget-subtitle" />
        </div>
        <div className="widget-control" />
      </div>
      <div className="widget-body">{children}</div>
      <div className="widget-footer" />
    </div>
  );
}

function ChartBody({ chart }: { chart: Chart }) {
  const box = useRef<HTMLDivElement>(null);
  const empty = !chart.labels.length;
  useEffect(() => {
    if (empty || !box.current) return;
    let live = true;
    import("frappe-charts").then(({ Chart: FrappeChart }) => {
      if (!live || !box.current) return;
      box.current.innerHTML = "";
      new FrappeChart(box.current, {
        data: { labels: chart.labels, datasets: [{ name: chart.name, values: chart.values }] },
        type: chart.type,
        colors: [chart.color],
        height: 240,
        maxSlices: ["pie", "donut"].includes(chart.type) ? 6 : 9,
        axisOptions: { xIsSeries: chart.type === "bar" && chart.name.includes("Month") ? 1 : 0, shortenYAxisNumbers: 1, xAxisMode: "tick" },
        tooltipOptions: { formatTooltipY: (value: number) => (chart.currency ? formatCurrency(value) : String(value)) },
      });
    });
    return () => {
      live = false;
    };
  }, [chart, empty]);
  if (empty) return <div className="chart-loading-state text-muted" style={{ height: 240 }}>No Data</div>;
  return <div className="chart-wrapper" ref={box} />;
}

export function WorkspacePage({ label }: { label: string }) {
  const pages = useWorkspaces(label);
  const page = pages?.find((entry) => entry.label === label);
  useCrumbs([]);

  return (
    <Page route="Workspaces" title={label} sidebar={pages ? <DeskSidebar pages={pages} selected={label} /> : null}>
      {pages && !page && <div className="text-muted">This workspace does not exist.</div>}
      {page && (
        <div id="editorjs" className="desk-page page-main-content">
          <div className="codex-editor">
            <div className="codex-editor__redactor">
              {!!page.number_cards?.length && <Header text="At a glance" />}
              {page.number_cards?.map((card) => (
                <Block key={card.name} width={3}>
                  <Widget name={card.name} kind="number-widget-box" title={<span className="ellipsis" title={card.name}>{card.name}</span>}>
                    <div className="widget-content">
                      <div className="number" style={{ color: card.color }}>
                        {card.currency ? formatCurrency(card.value) : card.value}
                      </div>
                    </div>
                  </Widget>
                </Block>
              ))}
              {page.charts?.map((chart) => (
                <Block key={chart.name} width={6}>
                  <Widget name={chart.name} kind="dashboard-widget-box" title={<span className="ellipsis" title={chart.name}>{chart.name}</span>}>
                    <ChartBody chart={chart} />
                  </Widget>
                </Block>
              ))}
              {!!page.shortcuts.length && <Header text="Shortcuts" />}
              {page.shortcuts.map((shortcut) => (
                <Block key={shortcut.label} width={3}>
                  <Link href={`/${shortcut.route}`} className="widget shortcut-widget-box" data-widget-name={shortcut.label} aria-label={shortcut.label}>
                    <div className="widget-head">
                      <div className="widget-label">
                        <div className="widget-title"><span className="ellipsis" title={shortcut.label}>{shortcut.label}</span></div>
                        <div className="widget-subtitle" />
                      </div>
                      <div className="widget-control" />
                    </div>
                    <div className="widget-body" />
                    <div className="widget-footer" />
                  </Link>
                </Block>
              ))}
              {!!page.cards.length && <Header text="Documents" />}
              {page.cards.map((card) => (
                <Block key={card.label} width={4}>
                  <Widget name={card.label} kind="links-widget-box" title={<span className="ellipsis" title={card.label}>{card.label}</span>}>
                    {card.links.map((link) => (
                      <Link key={link.route} href={`/${link.route}`} className="link-item ellipsis" title={link.label}>
                        <span className="link-content ellipsis">
                          <span className="link-text">{link.label}</span>
                        </span>
                      </Link>
                    ))}
                  </Widget>
                </Block>
              ))}
            </div>
          </div>
        </div>
      )}
    </Page>
  );
}
