export type Word = {word: string; start: number; end: number};
export type WordsFile = {duration?: number; words: Word[]};

export type Box = [number, number, number, number]; // x, y, w, h as 0-1 of the close photo

export type Callout = {at: string | number; box: Box; label: string; sub: string};
export type Con = {at: string | number; text: string};

export type Product = {
  brand: string;
  model: string;
  sub: string;
  /** file names under public/episodes/<ep>/ ; null shows a labelled placeholder */
  images: {hero: string | null; close: string | null; io: string | null};
  refPrice: number;
  dealPrice: number;
  /** the three marketplace prices merged into refPrice in block F */
  refSources: {name: string; price: number}[];
  chips: string[];
  callouts: Callout[];
  cons: Con[];
};

export type BlockId =
  | 'hook' | 'problem' | 'series' | 'tease' | 'reveal'
  | 'refprice' | 'deal' | 'specs' | 'cons' | 'outro';

export type EpisodeBlock = {id: BlockId; from: string | number};

/** What episode.json holds. Strings "word:<text>[#n]" become frames in resolve-cues. */
export type EpisodeInput = {
  episode: number;
  voice: string;
  product: Product;
  budget: number;
  channel: {name: string; logo: string | null};
  progress: {done: string[]; total: number};
  parts: string[];
  next: string[];
  /** keyword anchors inside blocks, name -> "word:..." */
  anchors: Record<string, string | number>;
  blocks: EpisodeBlock[];
  /** seconds to use for a "word:..." that --estimate cannot find in words.json */
  estimate?: Record<string, number>;
};

export type Resolved = Omit<EpisodeInput, 'anchors' | 'blocks' | 'product'> & {
  product: Omit<Product, 'callouts' | 'cons'> & {
    callouts: (Omit<Callout, 'at'> & {at: number})[];
    cons: (Omit<Con, 'at'> & {at: number})[];
  };
  fps: number;
  durationInFrames: number;
  anchors: Record<string, number>;
  blocks: {id: BlockId; from: number}[];
};

export type EventType =
  | 'draw' | 'popIn' | 'slideIn' | 'typeOn' | 'morph' | 'zoomThrough' | 'strike'
  | 'countUp' | 'scan' | 'highlight' | 'glitch' | 'riser' | 'reveal' | 'tick' | 'logo';

export type Ev = {id: string; type: EventType; at: number; dur: number; block: BlockId};
