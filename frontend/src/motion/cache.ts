/**
 * What was last on screen, so a page can draw at once and then refresh. Without it a photograph has
 * nothing to travel to (the next page would still be loading) and new search results would replace
 * the old ones with a skeleton instead of rearranging them. Every page still asks the API.
 */
import type { Listing } from "../api/client";

export type Found = { items: Listing[]; total: number; page: number };

const listings = new Map<number, Listing>();
const searches = new Map<string, Found>();
const KEPT_SEARCHES = 8;

export function rememberSearch(query: string, found: Found): void {
  searches.delete(query);
  searches.set(query, found);
  const oldest = searches.keys().next();
  if (searches.size > KEPT_SEARCHES && !oldest.done) searches.delete(oldest.value);
  for (const listing of found.items) listings.set(listing.id, listing);
}

export const lastSearch = (query: string): Found | undefined => searches.get(query);

export const seenListing = (id: number): Listing | undefined => listings.get(id);
