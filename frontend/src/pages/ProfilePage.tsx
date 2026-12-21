/** AUTH-09 (#366): foydalanuvchi profil sahifasi — ma'lumotlarni ko'rish, tahrirlash va rasm yuklash. */
import { type ChangeEvent, type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { api, fieldErrors, type Direction, type Me, type Profile } from "../api";
import Avatar from "../Avatar";
import Breadcrumbs from "../Breadcrumbs";
import BadgeList from "../gamification/BadgeList";
import LeaderboardPrivacy from "../gamification/LeaderboardPrivacy";
import { useMyXp } from "../gamification/xp";
import { type MessageKey, t } from "../i18n";
import { Skeleton } from "../ui";

const BIO_MAX_LENGTH = 300;
const PHOTO_MAX_BYTES = 1024 * 1024;
const ALLOWED_PHOTO_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);

const ROLE_KEY: Record<Me["role"], MessageKey> = {
  student: "role.student",
  instructor: "role.instructor",
  admin: "role.admin",
  super_admin: "role.super_admin",
};

export default function ProfilePage({
  me,
  onProfileUpdated,
}: {
  me: Me;
  onProfileUpdated: (photoUrl: string | null) => void;
}) {
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [directionName, setDirectionName] = useState<string | null>(null);

  const [bio, setBio] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [photoUrl, setPhotoUrl] = useState<string | null>(me.photo_url);

  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [photoBusy, setPhotoBusy] = useState(false);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [photoStatus, setPhotoStatus] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const xp = useMyXp(me.role === "student", me.hemis_id); // GAM-03 (#608): nishonlar

  const loadProfile = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    const res = await api<Profile>("/api/me/profile");
    if (res.ok) {
      setBio(res.data.bio ?? "");
      setEmail(res.data.email ?? "");
      setPhone(res.data.phone ?? "");
      setPhotoUrl(res.data.photo_url ?? null);
    } else if (res.networkError) {
      setLoadError(t("common.networkError"));
    } else {
      setLoadError(t("profile.loadError"));
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    let active = true;
    void (async () => {
      const profileReq = api<Profile>("/api/me/profile");
      const dirReq =
        me.direction !== null ? api<Direction[]>("/api/directions") : Promise.resolve(null);
      const [res, dirs] = await Promise.all([profileReq, dirReq]);
      if (!active) return;
      if (res.ok) {
        setBio(res.data.bio ?? "");
        setEmail(res.data.email ?? "");
        setPhone(res.data.phone ?? "");
        setPhotoUrl(res.data.photo_url ?? null);
      } else if (res.networkError) {
        setLoadError(t("common.networkError"));
      } else {
        setLoadError(t("profile.loadError"));
      }
      if (dirs?.ok && me.direction !== null) {
        const match = dirs.data.find((d) => d.id === me.direction);
        if (match) setDirectionName(match.name);
      }
      setLoading(false);
    })();
    return () => {
      active = false;
    };
  }, [me.direction]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function clearSelectedPhoto() {
    setSelectedFile(null);
    setPreviewUrl(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setPhotoError(null);
    setPhotoStatus(null);
    const file = event.target.files?.[0] ?? null;
    if (!file) {
      clearSelectedPhoto();
      return;
    }
    if (!ALLOWED_PHOTO_TYPES.has(file.type)) {
      clearSelectedPhoto();
      setPhotoError(t("profile.photoTypeError"));
      return;
    }
    if (file.size > PHOTO_MAX_BYTES) {
      clearSelectedPhoto();
      setPhotoError(t("profile.photoSizeError"));
      return;
    }
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  }

  async function uploadPhoto() {
    if (!selectedFile) return;
    setPhotoBusy(true);
    setPhotoError(null);
    setPhotoStatus(null);
    try {
      const body = new FormData();
      body.append("photo", selectedFile);
      const res = await api<Profile>("/api/me/profile/photo", {
        method: "PUT",
        body,
      });
      if (res.ok) {
        const nextUrl = res.data.photo_url ?? null;
        setPhotoUrl(nextUrl);
        clearSelectedPhoto();
        onProfileUpdated(nextUrl);
        setPhotoStatus(t("profile.photoSaved"));
      } else if (res.networkError) {
        setPhotoError(t("common.networkError"));
      } else if (res.status === 429) {
        setPhotoError(t("profile.rateLimit"));
      } else if (res.status === 400) {
        const found = fieldErrors(res.data);
        setPhotoError(found.photo ?? t("profile.photoFailed"));
      } else {
        setPhotoError(t("profile.photoFailed"));
      }
    } finally {
      setPhotoBusy(false);
    }
  }

  async function deletePhoto() {
    setPhotoBusy(true);
    setPhotoError(null);
    setPhotoStatus(null);
    try {
      const res = await api("/api/me/profile/photo", { method: "DELETE" });
      if (res.ok) {
        setPhotoUrl(null);
        clearSelectedPhoto();
        onProfileUpdated(null);
        setPhotoStatus(t("profile.photoDeleted"));
      } else if (res.networkError) {
        setPhotoError(t("common.networkError"));
      } else if (res.status === 429) {
        setPhotoError(t("profile.rateLimit"));
      } else {
        setPhotoError(t("profile.photoFailed"));
      }
    } finally {
      setPhotoBusy(false);
    }
  }

  async function submitProfile(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setErrors({});
    setFormError(null);
    setSaveSuccess(null);
    try {
      const res = await api<Profile>("/api/me/profile", {
        method: "PATCH",
        body: { bio, email, phone },
      });
      if (res.ok) {
        setBio(res.data.bio ?? "");
        setEmail(res.data.email ?? "");
        setPhone(res.data.phone ?? "");
        const nextUrl = res.data.photo_url ?? null;
        setPhotoUrl(nextUrl);
        onProfileUpdated(nextUrl);
        setSaveSuccess(t("profile.saved"));
      } else if (res.networkError) {
        setFormError(t("common.networkError"));
      } else if (res.status === 429) {
        setFormError(t("profile.rateLimit"));
      } else if (res.status === 400) {
        const found = fieldErrors(res.data);
        setErrors(found);
        if (Object.keys(found).length === 0) setFormError(t("profile.saveError"));
      } else {
        setFormError(t("profile.saveError"));
      }
    } finally {
      setSaving(false);
    }
  }

  const displayedPhoto = previewUrl ?? photoUrl;

  return (
    <main id="main" tabIndex={-1} className="app">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("profile.title") },
        ]}
      />
      <h1>{t("profile.title")}</h1>

      {loading && <Skeleton variant="card" lines={4} />}

      {!loading && loadError && (
        <div role="alert" className="alert alert-error profile-error-row">
          <span>{loadError}</span>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => void loadProfile()}
          >
            {t("common.retry")}
          </button>
        </div>
      )}

      {!loading && !loadError && (
        <div className="profile-layout">
          <section className="card section-panel" aria-labelledby="profile-info-title">
            <h2 id="profile-info-title">{t("profile.infoTitle")}</h2>
            <div className="profile-summary">
              <Avatar
                fullName={me.full_name}
                photoUrl={displayedPhoto}
                size="lg"
                alt={t("profile.photoAlt", { name: me.full_name })}
              />
              <dl className="profile-kv">
                <div>
                  <dt>{t("field.fullName")}</dt>
                  <dd>{me.full_name}</dd>
                </div>
                <div>
                  <dt>{t("field.hemisId")}</dt>
                  <dd className="profile-mono">{me.hemis_id}</dd>
                </div>
                <div>
                  <dt>{t("profile.role")}</dt>
                  <dd>
                    <span className="badge badge-info">{t(ROLE_KEY[me.role])}</span>
                  </dd>
                </div>
                {directionName && (
                  <div>
                    <dt>{t("field.direction")}</dt>
                    <dd>{directionName}</dd>
                  </div>
                )}
              </dl>
            </div>
          </section>

          {xp && <BadgeList xp={xp} />}
          {me.role === "student" && <LeaderboardPrivacy />}

          <section className="card section-panel" aria-labelledby="profile-photo-title">
            <h2 id="profile-photo-title">{t("profile.photoTitle")}</h2>
            <div className="field">
              <div className="file-picker">
                <input
                  ref={fileInputRef}
                  id="profile-photo-input"
                  type="file"
                  className="sr-only file-picker-input"
                  accept="image/png,image/jpeg,image/webp"
                  disabled={photoBusy}
                  onChange={handleFileChange}
                />
                <label
                  htmlFor="profile-photo-input"
                  className="btn btn-secondary file-picker-btn"
                >
                  {t("profile.photoLabel")}
                </label>
                <span className="file-picker-name">
                  {selectedFile ? selectedFile.name : t("file.noneSelected")}
                </span>
              </div>
              <small className="field-hint">{t("profile.photoHint")}</small>
            </div>
            {previewUrl && (
              <p className="field-hint">{t("profile.photoPreview")}</p>
            )}
            <div className="profile-photo-actions">
              {selectedFile && (
                <>
                  <button
                    type="button"
                    className="btn-primary"
                    disabled={photoBusy}
                    onClick={() => void uploadPhoto()}
                  >
                    {photoBusy ? t("profile.photoUploading") : t("profile.photoUpload")}
                  </button>
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={photoBusy}
                    onClick={clearSelectedPhoto}
                  >
                    {t("profile.photoCancel")}
                  </button>
                </>
              )}
              {photoUrl && (
                <button
                  type="button"
                  className="btn-danger-outline"
                  disabled={photoBusy}
                  onClick={() => void deletePhoto()}
                >
                  {t("profile.photoDelete")}
                </button>
              )}
            </div>
            {photoStatus && (
              <p role="status" className="alert alert-success">
                {photoStatus}
              </p>
            )}
            {photoError && (
              <p role="alert" className="alert alert-error">
                {photoError}
              </p>
            )}
          </section>

          <section className="card section-panel" aria-labelledby="profile-details-title">
            <h2 id="profile-details-title">{t("profile.detailsTitle")}</h2>
            {saveSuccess && (
              <p role="status" className="alert alert-success">
                {saveSuccess}
              </p>
            )}
            <form onSubmit={(e) => void submitProfile(e)} noValidate>
              <div className="field">
                <label htmlFor="profile-bio">{t("profile.bio")}</label>
                <textarea
                  id="profile-bio"
                  name="bio"
                  rows={4}
                  maxLength={BIO_MAX_LENGTH}
                  placeholder={t("profile.bioPlaceholder")}
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  aria-invalid={errors.bio ? true : undefined}
                  aria-describedby={errors.bio ? "bio-error" : "bio-hint"}
                />
                <small id="bio-hint" className="field-hint">
                  {t("profile.bioCount", { used: bio.length, max: BIO_MAX_LENGTH })}
                </small>
                {errors.bio && (
                  <p id="bio-error" className="field-error error">
                    {errors.bio}
                  </p>
                )}
              </div>

              <div className="field">
                <label htmlFor="profile-email">{t("profile.email")}</label>
                <input
                  id="profile-email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  maxLength={254}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  aria-invalid={errors.email ? true : undefined}
                  aria-describedby={errors.email ? "email-error" : undefined}
                />
                {errors.email && (
                  <p id="email-error" className="field-error error">
                    {errors.email}
                  </p>
                )}
              </div>

              <div className="field">
                <label htmlFor="profile-phone">{t("profile.phone")}</label>
                <input
                  id="profile-phone"
                  name="phone"
                  type="tel"
                  autoComplete="tel"
                  maxLength={32}
                  placeholder="+998 90 123 45 67"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  aria-invalid={errors.phone ? true : undefined}
                  aria-describedby={errors.phone ? "phone-error" : "phone-hint"}
                />
                <small id="phone-hint" className="field-hint">
                  {t("profile.phoneHint")}
                </small>
                {errors.phone && (
                  <p id="phone-error" className="field-error error">
                    {errors.phone}
                  </p>
                )}
              </div>

              {formError && (
                <p role="alert" className="alert alert-error">
                  {formError}
                </p>
              )}

              <button type="submit" className="btn-primary" disabled={saving}>
                {saving ? t("profile.saving") : t("profile.save")}
              </button>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}
