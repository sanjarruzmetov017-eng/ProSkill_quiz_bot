import React, { useState, useEffect } from 'react';
import { User, Copy, Check, BarChart3, Calendar, Loader2, LogOut } from 'lucide-react';

interface ProfileViewProps {
    userId: number;
    authData: { username: string; unique_id: string } | null;
    onLogout: () => void;
    apiBase: string;
}

interface ProfileData {
    username: string;
    unique_id: string;
    created_at: string;
    stats: {
        correct: number;
        wrong: number;
        streak: number;
        bestStreak: number;
        totalWords: number;
    };
}

const ProfileView: React.FC<ProfileViewProps> = ({ userId, authData, onLogout, apiBase }) => {
    const [profile, setProfile] = useState<ProfileData | null>(null);
    const [loading, setLoading] = useState(true);
    const [copied, setCopied] = useState(false);

    useEffect(() => {
        fetchProfile();
    }, [userId]);

    const fetchProfile = async () => {
        try {
            const res = await fetch(`${apiBase}/api/profile/${userId}`);
            if (res.ok) {
                const data = await res.json();
                setProfile(data);
            }
        } catch (err) {
            console.error("Profile fetch error:", err);
        } finally {
            setLoading(false);
        }
    };

    const copyToClipboard = () => {
        if (profile?.unique_id) {
            navigator.clipboard.writeText(profile.unique_id);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        }
    };

    const formatDate = (dateStr: string) => {
        const date = new Date(dateStr);
        return date.toLocaleDateString('uz-UZ', {
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center min-h-[50vh]">
                <Loader2 className="animate-spin text-amber-500" size={32} />
            </div>
        );
    }

    return (
        <div className="space-y-6 animate-in fade-in duration-500">
            {/* Profile Header */}
            <div className="glass rounded-3xl p-6 text-center space-y-4">
                <div className="w-20 h-20 mx-auto bg-gradient-to-br from-amber-500 to-orange-500 rounded-full flex items-center justify-center">
                    <User size={40} className="text-white" />
                </div>

                <div>
                    <h2 className="text-xl font-bold text-white">
                        {profile?.username || authData?.username || "Mehmon"}
                    </h2>
                    <p className="text-sm text-neutral-400">ProSkill Quiz foydalanuvchisi</p>
                </div>
            </div>

            {/* Unique ID Card */}
            {profile?.unique_id && (
                <div className="glass rounded-3xl p-5 space-y-3">
                    <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-neutral-400 uppercase tracking-wider">
                            Sizning ID
                        </span>
                        <button
                            onClick={copyToClipboard}
                            className="flex items-center gap-1 text-xs text-amber-500 hover:text-amber-400 transition-colors"
                        >
                            {copied ? <Check size={14} /> : <Copy size={14} />}
                            {copied ? "Nusxalandi!" : "Nusxa olish"}
                        </button>
                    </div>

                    <div className="bg-black/30 rounded-2xl p-4 text-center">
                        <span className="text-lg font-mono font-bold text-amber-500 tracking-widest">
                            {profile.unique_id}
                        </span>
                    </div>

                    <p className="text-xs text-neutral-500 text-center">
                        Bu ID faqat sizga tegishli va o'zgartirilmaydi
                    </p>
                </div>
            )}

            {/* Stats */}
            {profile?.stats && (
                <div className="glass rounded-3xl p-5 space-y-4">
                    <div className="flex items-center gap-2 text-neutral-300">
                        <BarChart3 size={18} />
                        <span className="font-semibold">Statistika</span>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                        <StatCard label="To'g'ri" value={profile.stats.correct} color="text-green-400" />
                        <StatCard label="Noto'g'ri" value={profile.stats.wrong} color="text-red-400" />
                        <StatCard label="So'zlar" value={profile.stats.totalWords} color="text-blue-400" />
                        <StatCard label="Eng yaxshi" value={profile.stats.bestStreak} color="text-amber-400" />
                    </div>
                </div>
            )}

            {/* Join Date */}
            {profile?.created_at && (
                <div className="glass rounded-3xl p-5 flex items-center gap-4">
                    <div className="w-10 h-10 bg-white/5 rounded-full flex items-center justify-center">
                        <Calendar size={18} className="text-neutral-400" />
                    </div>
                    <div>
                        <p className="text-xs text-neutral-400">A'zo bo'lgan sana</p>
                        <p className="text-white font-medium">{formatDate(profile.created_at)}</p>
                    </div>
                </div>
            )}

            {/* Logout Button */}
            <button
                onClick={onLogout}
                className="w-full py-4 glass border border-red-500/30 text-red-400 font-semibold rounded-2xl flex items-center justify-center gap-2 hover:bg-red-500/10 transition-colors btn-press"
            >
                <LogOut size={18} />
                Chiqish
            </button>
        </div>
    );
};

const StatCard: React.FC<{ label: string; value: number; color: string }> = ({ label, value, color }) => (
    <div className="bg-white/5 rounded-2xl p-4 text-center">
        <p className={`text-2xl font-bold ${color}`}>{value}</p>
        <p className="text-xs text-neutral-400 mt-1">{label}</p>
    </div>
);

export default ProfileView;
