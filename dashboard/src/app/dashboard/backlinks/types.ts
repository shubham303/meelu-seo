export interface BacklinkOpportunity {
  domain: string;
  linksTo: string[];
  domainRank?: number;
  domainSpamScore?: number;
  backlinkSpamScore?: number;
  dofollow: boolean;
  exampleUrl: string;
  exampleAnchor?: string;
  added?: boolean;
  note?: string;
}

export interface BacklinkTarget {
  domain: string;
  backlinks: number;
  fetchedAt: string;
}

export interface OwnBacklink {
  id: string;
  backlinkingDomain: string;
  backlinkingUrl: string;
  backlinkUrl: string;
  anchor?: string;
  dofollow?: boolean;
  domainRank?: number;
  firstSeen?: string;
}

export interface BacklinkSummary {
  domain: string;
  linkingSites: number;
  dofollowSites: number;
  medianDomainRank?: number;
  pagesLinked: number;
  fetchedAt?: string;
}
