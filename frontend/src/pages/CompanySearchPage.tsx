import { Building2, ExternalLink, PlusCircle, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import type { CompanyRecord, CompanySearchResult } from "../types";

export function CompanySearchPage() {
  const [query, setQuery] = useState("");
  const [searchResult, setSearchResult] = useState<CompanySearchResult | null>(null);
  const [referenceList, setReferenceList] = useState<CompanyRecord[]>([]);
  const [showAddForm, setShowAddForm] = useState(false);
  const [newComp, setNewComp] = useState({
    name: "",
    official_website: "",
    industry: "Technology",
    country: "India",
  });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api
      .get<CompanyRecord[]>("/company/list?limit=60")
      .then(setReferenceList)
      .catch(() => {});
  }, []);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setError("");
    setMsg("");
    setLoading(true);
    try {
      const res = await api.post<CompanySearchResult>("/company/search", { query: query.trim() });
      setSearchResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Company search failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAddCompany(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      const res = await api.post<{ name: string; message: string }>("/company/add", newComp);
      setMsg(`${res.name}: ${res.message}`);
      setShowAddForm(false);
      setNewComp({ name: "", official_website: "", industry: "Technology", country: "India" });
      const updated = await api.get<CompanyRecord[]>("/company/list?limit=60");
      setReferenceList(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add company.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
            <Search className="h-6 w-6 text-brand-blue" />
            Company Reference Search &amp; Lookup
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Search our 50-company established reference database, detect spelling variations, or
            add a new company for tracking.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowAddForm((p) => !p)}
          className="inline-flex items-center gap-1.5 rounded-xl border border-brand-border bg-white px-4 py-2 text-xs font-semibold text-brand-navy hover:bg-slate-50"
        >
          <PlusCircle className="h-4 w-4 text-brand-blue" />
          Add New Company for Verification
        </button>
      </div>

      {msg && (
        <div className="rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800">
          {msg}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {showAddForm && (
        <form onSubmit={handleAddCompany} className="card-surface p-6 space-y-4">
          <h2 className="text-sm font-bold text-brand-navy">Submit Company for Tracking</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <input
              type="text"
              required
              value={newComp.name}
              onChange={(e) => setNewComp({ ...newComp, name: e.target.value })}
              placeholder="Legal / Company Name"
              className="rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
            <input
              type="text"
              required
              value={newComp.official_website}
              onChange={(e) => setNewComp({ ...newComp, official_website: e.target.value })}
              placeholder="https://company-website.com"
              className="rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
            <input
              type="text"
              required
              value={newComp.industry}
              onChange={(e) => setNewComp({ ...newComp, industry: e.target.value })}
              placeholder="Industry"
              className="rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
            <input
              type="text"
              required
              value={newComp.country}
              onChange={(e) => setNewComp({ ...newComp, country: e.target.value })}
              placeholder="Country"
              className="rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            className="rounded-xl bg-brand-blue px-5 py-2 text-xs font-bold text-white hover:bg-blue-700"
          >
            Save Company Record
          </button>
        </form>
      )}

      <form onSubmit={handleSearch} className="card-surface p-5 flex flex-wrap gap-3">
        <input
          type="text"
          required
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search company name or domain (e.g. TCS, Infosys, Microsoft, Microsft)..."
          className="flex-1 min-w-[240px] rounded-lg border border-brand-border px-4 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-brand-blue px-6 py-2.5 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Searching..." : "Search Database"}
        </button>
      </form>

      {searchResult && (
        <div className="space-y-4">
          {searchResult.not_found_notice && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
              {searchResult.not_found_notice}
            </div>
          )}

          {searchResult.matches.length > 0 && (
            <div className="card-surface p-5 space-y-3">
              <h2 className="text-sm font-bold text-brand-navy">
                Matching Company Records ({searchResult.matches.length})
              </h2>
              <div className="grid gap-3 md:grid-cols-2">
                {searchResult.matches.map((c) => (
                  <div key={c.id} className="rounded-xl border border-brand-border bg-brand-bg p-4">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-bold text-brand-navy">{c.name}</p>
                        <p className="text-xs text-slate-600">
                          {c.industry} • {c.country}
                        </p>
                      </div>
                      <span className="rounded-full bg-brand-soft px-2.5 py-0.5 text-[10px] font-bold text-brand-blue">
                        {c.classification}
                      </span>
                    </div>
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                      <a
                        href={c.official_website}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-mono text-brand-blue hover:underline"
                      >
                        {c.official_domain} <ExternalLink className="h-3 w-3" />
                      </a>
                      <Link
                        to={`/dashboard/company-verify?company=${encodeURIComponent(c.name)}`}
                        className="font-semibold text-brand-navy hover:text-brand-blue"
                      >
                        Run Full 4-Check Verification →
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {searchResult.possible_spelling_variations.length > 0 && (
            <div className="rounded-xl border border-red-200 bg-red-50/60 p-5 space-y-3">
              <h2 className="text-sm font-bold text-red-900">
                Possible Spelling Variations / Lookalike Matches
              </h2>
              <p className="text-xs text-red-800">
                Your search term closely resembles established companies below. Scammers frequently
                alter one character to impersonate known brands.
              </p>
              <div className="grid gap-3 md:grid-cols-2">
                {searchResult.possible_spelling_variations.map((c) => (
                  <div key={c.id} className="rounded-lg border border-red-200 bg-white p-3 text-xs">
                    <p className="font-bold text-brand-navy">{c.name}</p>
                    <p className="font-mono text-brand-blue mt-0.5">{c.official_website}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <div className="card-surface overflow-hidden">
        <div className="border-b border-brand-border px-5 py-4 flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-sm font-bold text-brand-navy">
            <Building2 className="h-4 w-4 text-brand-blue" />
            Reference Company Directory ({referenceList.length} Companies)
          </h2>
          <span className="text-xs text-slate-500">
            Reference records confirm corporate identity only, not job offer safety.
          </span>
        </div>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-left text-xs">
            <thead className="bg-brand-bg uppercase text-slate-500 sticky top-0">
              <tr>
                <th className="px-5 py-3">Company</th>
                <th className="px-5 py-3">Official Domain</th>
                <th className="px-5 py-3">Industry</th>
                <th className="px-5 py-3">Country</th>
                <th className="px-5 py-3">Classification</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border">
              {referenceList.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="px-5 py-2.5 font-semibold text-brand-navy">{c.name}</td>
                  <td className="px-5 py-2.5 font-mono text-brand-blue">
                    <a href={c.official_website} target="_blank" rel="noreferrer" className="hover:underline">
                      {c.official_domain}
                    </a>
                  </td>
                  <td className="px-5 py-2.5 text-slate-600">{c.industry}</td>
                  <td className="px-5 py-2.5 text-slate-600">{c.country}</td>
                  <td className="px-5 py-2.5">{c.classification}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
