import React, { useRef, useState } from 'react';
import { Upload, X } from 'lucide-react';
import type { GarmentPhotoType, OutfitItem } from '../types';
import { createCustomSkuApi } from '../lib/apiClient';
import { readAndCompressFile } from '../utils/imageTools';

interface AddSkuModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: (item: OutfitItem) => void;
}

export const AddSkuModal: React.FC<AddSkuModalProps> = ({
  open,
  onClose,
  onCreated,
}) => {
  const fileRef = useRef<HTMLInputElement | null>(null);
  const [title, setTitle] = useState('');
  const [designer, setDesigner] = useState('Showroom Counter Stock');
  const [garmentType, setGarmentType] = useState('Saree');
  const [gender, setGender] = useState<'Women' | 'Men'>('Women');
  const [garmentPhotoType, setGarmentPhotoType] = useState<GarmentPhotoType>('folded-saree');
  const [buyPrice, setBuyPrice] = useState('8500');
  const [fabric, setFabric] = useState('Pure Handloom Zari Silk');
  const [imageDataUrl, setImageDataUrl] = useState<string>('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    try {
      const compressed = await readAndCompressFile(file, {
        maxDimension: 720,
        quality: 0.78,
        maxChars: 210_000,
      });
      setImageDataUrl(compressed);
    } catch {
      setError('Could not process selected garment image.');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!title.trim()) {
      setError('Please enter a garment title or counter SKU name.');
      return;
    }
    if (!imageDataUrl) {
      setError('Please upload a clear photo of the saree, kurta, or folded fabric packet.');
      return;
    }

    setSubmitting(true);
    try {
      const item = await createCustomSkuApi({
        title: title.trim(),
        designer: designer.trim(),
        garmentType,
        gender,
        garmentPhotoType,
        buyPrice: Number(buyPrice) || 4999,
        fabric: fabric.trim(),
        imageDataUrl,
      });
      onCreated(item);
      setTitle('');
      setImageDataUrl('');
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Network error while adding counter SKU.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Add Showroom Counter Garment"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4 backdrop-blur-sm"
    >
      <div
        className="w-full max-w-lg rounded-sm border shadow-2xl"
        style={{ backgroundColor: 'var(--bg-surface)', borderColor: 'var(--border)' }}
      >
        <div className="flex items-center justify-between border-b px-5 py-4" style={{ borderColor: 'var(--border)' }}>
          <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
            Add Showroom Counter Garment
          </h2>
          <button type="button" onClick={onClose} aria-label="Close Add SKU modal" style={{ color: 'var(--text-secondary)' }}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-5">
          <div>
            <label htmlFor="sku-title" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
              Garment Name / Counter Tag
            </label>
            <input
              id="sku-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Varanasi Red-Gold Banarasi Folded Saree #402"
              className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="sku-type" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Garment Type
              </label>
              <select
                id="sku-type"
                value={garmentType}
                onChange={(e) => setGarmentType(e.target.value)}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              >
                <option value="Saree">Saree</option>
                <option value="Lehenga">Lehenga</option>
                <option value="Salwar Suit">Salwar Suit / Anarkali</option>
                <option value="Daily Kurti">Daily Kurti</option>
                <option value="Sherwani">Sherwani / Bandhgala</option>
                <option value="Kurta Set">Kurta Pajama</option>
                <option value="Shirt & Pant">Shirt &amp; Pant</option>
              </select>
            </div>
            <div>
              <label htmlFor="sku-photo-type" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Photo Format
              </label>
              <select
                id="sku-photo-type"
                value={garmentPhotoType}
                onChange={(e) => setGarmentPhotoType(e.target.value as GarmentPhotoType)}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              >
                <option value="folded-saree">Folded Unopened Saree Packet</option>
                <option value="folded-salwar">Unstitched Salwar Thaan</option>
                <option value="folded-kurta">Unstitched Kurta Fabric</option>
                <option value="folded-shirting">Shirting + Suiting Box</option>
                <option value="standard">Mannequin / Flat-Lay Photo</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label htmlFor="sku-gender" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Department
              </label>
              <select
                id="sku-gender"
                value={gender}
                onChange={(e) => setGender(e.target.value as 'Women' | 'Men')}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              >
                <option value="Women">Women</option>
                <option value="Men">Men</option>
              </select>
            </div>
            <div>
              <label htmlFor="sku-price" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Price (₹)
              </label>
              <input
                id="sku-price"
                type="number"
                value={buyPrice}
                onChange={(e) => setBuyPrice(e.target.value)}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm font-mono-tabular"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
            </div>
            <div>
              <label htmlFor="sku-designer" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Loom / Brand
              </label>
              <input
                id="sku-designer"
                type="text"
                value={designer}
                onChange={(e) => setDesigner(e.target.value)}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
            </div>
          </div>

          <div>
            <label htmlFor="sku-fabric" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
              Fabric &amp; Zari Details
            </label>
            <input
              id="sku-fabric"
              type="text"
              value={fabric}
              onChange={(e) => setFabric(e.target.value)}
              className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
            />
          </div>

          <div>
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              className="flex w-full items-center justify-center gap-2 rounded-sm border border-dashed px-4 py-5 text-sm font-medium"
              style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
            >
              <Upload className="h-4 w-4" />
              {imageDataUrl ? 'Change Garment Photo' : 'Upload Folded Saree / Counter Garment Photo'}
            </button>
            <input ref={fileRef} type="file" accept="image/*" onChange={handleFile} className="hidden" />
            {imageDataUrl && (
              <div className="mt-2 flex items-center gap-3">
                <img src={imageDataUrl} alt="Uploaded counter SKU preview" className="h-16 w-12 object-cover border" />
                <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>Ready to add to live showroom catalog</span>
              </div>
            )}
          </div>

          {error && (
            <p role="alert" className="border px-3 py-2 text-xs font-medium" style={{ borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}>
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-sm border px-4 py-2 text-xs font-semibold uppercase tracking-wider"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-sm px-5 py-2 text-xs font-semibold uppercase tracking-wider disabled:opacity-50"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
            >
              {submitting ? 'Adding...' : 'Add & Select'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
