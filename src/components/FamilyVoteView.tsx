import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ArrowLeft,
  Check,
  Copy,
  Crown,
  Heart,
  MessageCircle,
  RefreshCw,
  Users,
} from 'lucide-react';
import type { FamilyPoll, StoreConfig } from '../types';
import { castFamilyPollVoteApi, fetchFamilyPollApi } from '../lib/apiClient';
import { buildFamilyVoteWhatsAppUrl, tallyFamilyPoll } from '../server/pureLogic';

interface FamilyVoteViewProps {
  pollId: string;
  storeConfig: StoreConfig;
  onBackToStudio: () => void;
}

const RELATION_OPTIONS = [
  'Mother / Maa',
  'Sister / Didi',
  'Bhabhi',
  'Fiancé / Partner',
  'Father / Papa',
  'Mausi / Bua',
  'Friend',
];

export const FamilyVoteView: React.FC<FamilyVoteViewProps> = ({
  pollId,
  storeConfig,
  onBackToStudio,
}) => {
  const [poll, setPoll] = useState<FamilyPoll | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedOptionId, setSelectedOptionId] = useState<string>('');
  const [voterName, setVoterName] = useState('');
  const [relation, setRelation] = useState('Mother / Maa');
  const [comment, setComment] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [voteSuccess, setVoteSuccess] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const loadPoll = useCallback(
    async (silent = false) => {
      if (!silent) setLoading(true);
      try {
        const fetched = await fetchFamilyPollApi(pollId);
        setPoll(fetched);
        setError(null);
        setSelectedOptionId((prev) => prev || fetched.options[0]?.id || '');
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Family Vote link could not be loaded.');
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [pollId],
  );

  useEffect(() => {
    void loadPoll(false);
    const interval = window.setInterval(() => {
      void loadPoll(true);
    }, 6000);
    return () => window.clearInterval(interval);
  }, [loadPoll]);

  const tally = useMemo(
    () => (poll ? tallyFamilyPoll(poll.options, poll.votes) : null),
    [poll],
  );

  const shareUrl =
    typeof window !== 'undefined' ? `${window.location.origin}/vote/${pollId}` : `/vote/${pollId}`;

  const handleVoteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!poll || !selectedOptionId) return;
    setError(null);
    setVoteSuccess(null);

    if (voterName.trim().length < 2) {
      setError('Please enter your name so the family knows who voted.');
      return;
    }

    setSubmitting(true);
    try {
      const res = await castFamilyPollVoteApi(poll.id, {
        optionId: selectedOptionId,
        voterName: voterName.trim(),
        relation,
        comment: comment.trim(),
      });
      setPoll(res.poll);
      const chosen = res.poll.options.find((o) => o.id === selectedOptionId);
      setVoteSuccess(`Vote recorded for "${chosen?.title || 'Selected Look'}" — thank you, ${voterName.trim()}!`);
      setComment('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save vote.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCopyLink = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      // clipboard blocked in iframe
    }
  };

  if (loading) {
    return (
      <div className="border p-12 text-center" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
        <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
          Loading live Family Vote shortlist...
        </p>
      </div>
    );
  }

  if (!poll || !tally) {
    return (
      <div className="mx-auto max-w-xl border p-8 text-center space-y-4" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
        <h1 className="font-display text-3xl font-semibold" style={{ color: 'var(--text-primary)' }}>
          Family Vote Not Found
        </h1>
        <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
          {error || 'This shortlist link may have expired or does not exist.'}
        </p>
        <button
          type="button"
          onClick={onBackToStudio}
          className="inline-flex items-center gap-2 rounded-sm px-5 py-2.5 text-xs font-semibold uppercase tracking-wider"
          style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Try-On Studio
        </button>
      </div>
    );
  }

  const waUrl = buildFamilyVoteWhatsAppUrl({
    storeName: poll.storeName || storeConfig.storeName,
    pollTitle: poll.title,
    occasion: poll.occasion,
    voteUrl: shareUrl,
  });

  return (
    <div className="space-y-8">
      {/* Header Banner */}
      <section className="flex flex-wrap items-end justify-between gap-4 border-b pb-5" style={{ borderColor: 'var(--border)' }}>
        <div className="space-y-1.5">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em]" style={{ color: 'var(--gold)' }}>
            WHATSAPP FAMILY VOTE · {poll.storeName} · LIVE POLL {poll.id}
          </p>
          <h1 className="font-display text-4xl font-semibold" style={{ color: 'var(--text-primary)' }}>
            {poll.title}
          </h1>
          <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
            Occasion: <strong>{poll.occasion}</strong> · Shortlisted by <strong>{poll.createdByLabel}</strong> ·{' '}
            <span className="font-mono-tabular font-semibold" style={{ color: 'var(--accent)' }}>
              {tally.totalVotes} {tally.totalVotes === 1 ? 'family vote' : 'family votes'}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => void loadPoll(true)}
            className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-semibold uppercase tracking-wider"
            style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh Votes
          </button>
          <button
            type="button"
            onClick={() => void handleCopyLink()}
            className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-semibold uppercase tracking-wider"
            style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
          >
            {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
            {copied ? 'Link Copied' : 'Copy Link'}
          </button>
          <a
            href={waUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-sm px-4 py-2 text-xs font-semibold uppercase tracking-wider"
            style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
          >
            <MessageCircle className="h-3.5 w-3.5" />
            Share in Family Group
          </a>
        </div>
      </section>

      {/* Shortlisted Looks Grid */}
      <section className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        {poll.options.map((opt, idx) => {
          const stat = tally.breakdown.find((b) => b.optionId === opt.id);
          const isSelected = selectedOptionId === opt.id;
          return (
            <button
              key={opt.id}
              type="button"
              onClick={() => setSelectedOptionId(opt.id)}
              aria-pressed={isSelected}
              className="group flex flex-col border text-left transition-all focus:outline-none"
              style={{
                backgroundColor: 'var(--bg-surface)',
                borderColor: isSelected ? 'var(--accent)' : 'var(--border)',
                boxShadow: isSelected ? '0 0 0 2px var(--accent)' : 'var(--shadow-card)',
              }}
            >
              <div className="relative aspect-[3/4] w-full overflow-hidden bg-[var(--bg-subtle)]">
                <img
                  src={opt.imageUrl}
                  alt={opt.title}
                  className="h-full w-full object-cover object-top transition-transform duration-300 group-hover:scale-[1.02]"
                />
                {stat?.isLeader && (
                  <span
                    className="absolute left-3 top-3 inline-flex items-center gap-1 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider"
                    style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                  >
                    <Crown className="h-3 w-3" />
                    Family Favorite
                  </span>
                )}
              </div>

              <div className="flex flex-1 flex-col justify-between p-4 space-y-3">
                <div className="space-y-1">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.14em]" style={{ color: 'var(--gold)' }}>
                    Option {idx + 1} {opt.price > 0 ? `· ₹${opt.price.toLocaleString('en-IN')}` : ''}
                  </p>
                  <h2 className="font-display text-xl font-semibold leading-snug" style={{ color: 'var(--text-primary)' }}>
                    {opt.title}
                  </h2>
                  {opt.subtitle && (
                    <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                      {opt.subtitle}
                    </p>
                  )}
                </div>

                {/* Live Tally Bar */}
                <div className="space-y-1.5 border-t pt-3" style={{ borderColor: 'var(--border)' }}>
                  <div className="flex items-center justify-between font-mono-tabular text-xs">
                    <span style={{ color: 'var(--text-primary)' }}>
                      {stat?.count || 0} {(stat?.count || 0) === 1 ? 'vote' : 'votes'}
                    </span>
                    <strong style={{ color: 'var(--accent)' }}>{stat?.percent || 0}%</strong>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden" style={{ backgroundColor: 'var(--bg-subtle)' }}>
                    <div
                      className="h-full transition-all duration-300"
                      style={{ width: `${stat?.percent || 0}%`, backgroundColor: 'var(--accent)' }}
                    />
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </section>

      {/* Voting Form + Family Comments */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        <form
          onSubmit={handleVoteSubmit}
          className="space-y-4 border p-6 lg:col-span-6"
          style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
        >
          <div className="flex items-center gap-2">
            <Heart className="h-4 w-4" style={{ color: 'var(--accent)' }} />
            <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              Cast Your Family Vote
            </h2>
          </div>

          <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
            Selected favorite:{' '}
            <strong style={{ color: 'var(--accent)' }}>
              {poll.options.find((o) => o.id === selectedOptionId)?.title || 'Tap any outfit above'}
            </strong>
          </p>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="fv-name" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Your Name
              </label>
              <input
                id="fv-name"
                type="text"
                maxLength={60}
                value={voterName}
                onChange={(e) => setVoterName(e.target.value)}
                placeholder="e.g. Sunita Sharma"
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
            </div>

            <div>
              <label htmlFor="fv-relation" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Relation
              </label>
              <select
                id="fv-relation"
                value={relation}
                onChange={(e) => setRelation(e.target.value)}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              >
                {RELATION_OPTIONS.map((rel) => (
                  <option key={rel} value={rel}>
                    {rel}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="fv-comment" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
              Quick Blessing or Styling Note (Optional)
            </label>
            <input
              id="fv-comment"
              type="text"
              maxLength={220}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="e.g. Option 1 zari border will shine in mandap lighting!"
              className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
            />
          </div>

          {error && (
            <p role="alert" className="border px-3 py-2 text-xs" style={{ borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}>
              {error}
            </p>
          )}
          {voteSuccess && (
            <p className="flex items-center gap-2 border px-3 py-2 text-xs font-medium" style={{ borderColor: 'var(--gold)', backgroundColor: 'var(--gold-soft)', color: 'var(--text-primary)' }}>
              <Check className="h-4 w-4 shrink-0" style={{ color: 'var(--gold)' }} />
              {voteSuccess}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting || !selectedOptionId}
            className="w-full rounded-sm px-5 py-3 text-xs font-semibold uppercase tracking-wider disabled:opacity-50"
            style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
          >
            {submitting ? 'Submitting Vote...' : 'Submit My Vote Live'}
          </button>
        </form>

        {/* Live Family Feed */}
        <div
          className="space-y-4 border p-6 lg:col-span-6"
          style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Users className="h-4 w-4" style={{ color: 'var(--gold)' }} />
              <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                Live Family Responses ({poll.votes.length})
              </h2>
            </div>
            <span className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>
              Auto-updates every 6s
            </span>
          </div>

          {poll.votes.length === 0 ? (
            <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
              No family votes yet. Share this link in your WhatsApp family group so relatives can vote from anywhere in India or abroad.
            </p>
          ) : (
            <ul className="divide-y max-h-[320px] overflow-y-auto pr-1 thin-scroll" style={{ borderColor: 'var(--border)' }}>
              {poll.votes.map((v) => {
                const chosen = poll.options.find((o) => o.id === v.optionId);
                return (
                  <li key={v.id} className="py-3 space-y-1">
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span className="font-semibold" style={{ color: 'var(--text-primary)' }}>
                        {v.voterName}{' '}
                        <span className="font-normal" style={{ color: 'var(--text-secondary)' }}>
                          ({v.relation})
                        </span>
                      </span>
                      <span className="font-medium" style={{ color: 'var(--accent)' }}>
                        Voted: {chosen?.title || 'Look'}
                      </span>
                    </div>
                    {v.comment && (
                      <p className="text-xs italic" style={{ color: 'var(--text-secondary)' }}>
                        &ldquo;{v.comment}&rdquo;
                      </p>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
};
