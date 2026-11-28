import { brandMetadata, originalBrand } from '@/lib/cms-brand';
import { applyCmsSeo } from '@/lib/cms-seo';
import { siteUrl } from '@/lib/api/server';
import { draftMode } from 'next/headers';
import { CmsDraftSelection } from '@/components/cms-draft-selection';
import { sectionAttributes } from '@/lib/cms-selection';
import { supportedSections } from '@/lib/section-compat';
import { needsHomeFallback } from '@/lib/cms-preview';
import { locale } from 'next/root-params';
import { getDictionary } from './dictionaries';
import { getBrand, getHome, getCatalog, getTaxonomy, getSettings } from '@/lib/api/server';
import type { Section } from '@/lib/api/types';
import { isLocale } from '@/lib/i18n';
import { notFound } from 'next/navigation';
import { href } from '@/lib/routes';
import { HomeSection } from '@/components/home-sections';
import { pageMetadata, PageAlternates } from '@/lib/metadata';
import { ScrollReveal } from '@/components/scroll-reveal';

// Catalog/CMS data is read from the API at request time (it is unreachable at build
// time), so navigations into this segment are allowed to wait for it.
export const instant = false;
export async function generateMetadata() {
  const current = await locale(); if (!isLocale(current)) notFound(); const dict = await getDictionary();
  const home = await getHome(current);
  const settings = await getSettings(current);
  const brand = await getBrand(current).catch(() => originalBrand);
  const hero = home.sections.find(section => section.kind === 'hero');
  const heroImage = hero?.kind === 'hero' ? hero.image?.src : undefined;
  return applyCmsSeo(brandMetadata({...brand, icon: null}, pageMetadata(settings.seo_home_title || dict.meta.title, settings.seo_home_description || dict.meta.description, current, { es: '/es', en: '/en' }, heroImage)), home.seo, siteUrl, (await draftMode()).isEnabled);
}
export default async function Home() {
  const current = await locale(); if (!isLocale(current)) notFound();
  const dict = await getDictionary();
  const home = await getHome(current);
  let sections = supportedSections(home.sections);
  if (needsHomeFallback(home)) {
    const [taxonomy, catalog] = await Promise.all([getTaxonomy(current), getCatalog(current, 'sort=newest&page_size=8')]);
    sections = [
      { id: 'hero', kind: 'hero', schema_version: 1, title: dict.home.title.join('\n'), subtitle: dict.home.lede, image: null, cta: { label: dict.ui.explore, href: href('catalog', current), external: false } },
      { id: 'statement', kind: 'statement', schema_version: 1, title: dict.home.statement, body: dict.home.statementBody },
      { id: 'stones', kind: 'stone_panels', schema_version: 1, title: dict.home.stones, subtitle: dict.home.stonesSubtitle, stones: taxonomy.stones.map(x => ({ ...x, description: '', image: x.cover_image ? { src: x.cover_image, srcset: '', width: 2400, height: 1350, alt: x.name } : null, href: href('stone', current, x.slug) })) },
      { id: 'new', kind: 'collection_rail', schema_version: 1, title: dict.home.newest, subtitle: dict.home.newestSubtitle, collection: { slug: '', name: dict.nav.catalog, href: href('catalog', current) }, pieces: catalog.results },
      { id: 'story', kind: 'story', schema_version: 1, title: dict.home.storyTitle, body: dict.home.storyBody, image: null, cta: { label: dict.nav.story, href: href('story', current), external: false } },
      { id: 'personalize', kind: 'personalize', schema_version: 1, title: dict.home.customTitle, body: dict.home.customBody, image: null, cta: { label: dict.nav.personalize, href: href('personalize', current), external: false } },
    ] satisfies Section[];
  }
  const draft = (await draftMode()).isEnabled;
  const firstHero = sections.find(x => x.kind === 'hero')?.id;
  return <main id="main" className="home-page"><ScrollReveal /><PageAlternates alternates={{ es: '/es', en: '/en' }} />{firstHero === undefined && <h1 className="sr-only">{dict.meta.title}</h1>}{draft && <CmsDraftSelection />}{sections.map(section => draft ? <div key={section.id} {...sectionAttributes(true, section.id)}><HomeSection section={section} locale={current} dict={dict} firstHero={section.id === firstHero} /></div> : <HomeSection key={section.id} section={section} locale={current} dict={dict} firstHero={section.id === firstHero} />)}</main>;
}
