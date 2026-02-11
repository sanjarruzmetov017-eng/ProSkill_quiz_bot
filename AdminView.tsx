import React, { useState, useEffect } from 'react';
import { Users, BookOpen, Send, Loader2, Search, MessageSquare, BarChart2, Trash2 } from 'lucide-react';

interface AdminStats {
    total_users: number;
    total_words: number;
    users_with_words: number;
    active_rooms: number;
}

interface AdminUser {
    user_id: number;
    username: string;
    created_at: string;
    words_count: number;
    correct_count: number;
}

interface AdminViewProps {
    userId: number;
    apiBase: string;
}

const AdminView: React.FC<AdminViewProps> = ({ userId, apiBase }) => {
    const [stats, setStats] = useState<AdminStats | null>(null);
    const [users, setUsers] = useState<AdminUser[]>([]);
    const [loading, setLoading] = useState(true);
    const [broadcastMsg, setBroadcastMsg] = useState('');
    const [photoUrl, setPhotoUrl] = useState('');
    const [sending, setSending] = useState(false);
    const [searchQuery, setSearchQuery] = useState('');

    const fetchAdminData = async () => {
        try {
            const [statsRes, usersRes] = await Promise.all([
                fetch(`${apiBase}/api/admin/stats?user_id=${userId}`),
                fetch(`${apiBase}/api/admin/users?user_id=${userId}`)
            ]);

            if (statsRes.ok) setStats(await statsRes.json());
            if (usersRes.ok) setUsers(await usersRes.json());
        } catch (e) {
            console.error("Admin data fetch error:", e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchAdminData();
    }, [userId, apiBase]);

    const handleBroadcast = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!broadcastMsg.trim()) return;

        setSending(true);
        try {
            const res = await fetch(`${apiBase}/api/admin/broadcast`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: broadcastMsg,
                    admin_id: userId,
                    photo_url: photoUrl.trim() || null
                })
            });
            if (res.ok) {
                const data = await res.json();
                alert(`Habar ${data.sent_count} ta foydalanuvchiga yuborildi!`);
                setBroadcastMsg('');
                setPhotoUrl('');
            }
        } catch (e) {
            alert("Xabar yuborishda xatolik yuz berdi.");
        } finally {
            setSending(false);
        }
    };

    const handleDeleteUser = async (targetId: number) => {
        if (!window.confirm(`Haqiqatan ham foydalanuvchini (ID: ${targetId}) o'chirmoqchimisiz? Barcha so'zlari o'chadi!`)) return;

        try {
            const res = await fetch(`${apiBase}/api/admin/users/${targetId}?admin_id=${userId}`, {
                method: 'DELETE'
            });
            if (res.ok) {
                setUsers(users.filter(u => u.user_id !== targetId));
            }
        } catch (e) {
            alert("O'chirishda xatolik yuz berdi.");
        }
    };

    const filteredUsers = users.filter(u =>
        u.username?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        u.user_id.toString().includes(searchQuery)
    );

    if (loading) {
        return (
            <div className="flex flex-col items-center justify-center p-20 text-neutral-500">
                <Loader2 className="animate-spin mb-2" />
                <p>Admin ma'lumotlari yuklanmoqda...</p>
            </div>
        );
    }

    return (
        <div className="space-y-6 animate-in fade-in duration-500 pb-10">
            {/* Stats Grid */}
            <div className="grid grid-cols-2 gap-3">
                <div className="glass p-4 rounded-2xl border-white/5">
                    <div className="flex items-center gap-2 mb-1">
                        <Users size={14} className="text-amber-500" />
                        <span className="text-[10px] font-bold text-neutral-500 uppercase tracking-widest">Foydalanuvchilar</span>
                    </div>
                    <p className="text-2xl font-black text-white">{stats?.total_users || 0}</p>
                </div>
                <div className="glass p-4 rounded-2xl border-white/5">
                    <div className="flex items-center gap-2 mb-1">
                        <BookOpen size={14} className="text-amber-500" />
                        <span className="text-[10px] font-bold text-neutral-500 uppercase tracking-widest">Jami So'zlar</span>
                    </div>
                    <p className="text-2xl font-black text-white">{stats?.total_words || 0}</p>
                </div>
            </div>

            {/* Broadcast Form */}
            <div className="glass p-5 rounded-2xl border-white/5 space-y-4">
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <MessageSquare size={16} className="text-amber-500" /> Reklama / Xabar (Broadcast)
                </h3>
                <form onSubmit={handleBroadcast} className="space-y-3">
                    <input
                        type="text"
                        placeholder="Rasm URL (ixtiyoriy)..."
                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-xs focus:outline-none focus:border-amber-500/50 text-white"
                        value={photoUrl}
                        onChange={(e) => setPhotoUrl(e.target.value)}
                    />
                    <textarea
                        placeholder="Barcha foydalanuvchilarga xabar yuborish..."
                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-amber-500/50 min-h-[100px] resize-none text-white"
                        value={broadcastMsg}
                        onChange={(e) => setBroadcastMsg(e.target.value)}
                    />
                    <button
                        type="submit"
                        disabled={sending || !broadcastMsg.trim()}
                        className="w-full py-4 bg-amber-500 text-black font-black rounded-xl text-xs btn-press flex items-center justify-center gap-2 disabled:opacity-50 disabled:grayscale"
                    >
                        {sending ? <Loader2 className="animate-spin" size={16} /> : <Send size={16} />}
                        REKLAMANI YUBORISH
                    </button>
                </form>
            </div>

            {/* User Management */}
            <div className="glass p-5 rounded-2xl border-white/5 space-y-4">
                <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                        <Users size={16} className="text-amber-500" /> Foydalanuvchilar
                    </h3>
                    <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-neutral-500" size={12} />
                        <input
                            type="text"
                            placeholder="Qidirish..."
                            className="bg-black/40 border border-white/10 rounded-lg pl-8 pr-3 py-1.5 text-[10px] focus:outline-none focus:border-amber-500/50 text-white w-32"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                        />
                    </div>
                </div>

                <div className="space-y-2 max-h-[400px] overflow-y-auto pr-1 custom-scrollbar">
                    {filteredUsers.map(u => (
                        <div key={u.user_id} className="bg-white/2 border border-white/5 rounded-xl p-3 flex items-center justify-between">
                            <div className="flex-1 min-w-0">
                                <p className="text-xs font-bold text-white truncate">{u.username || "Noma'lum"}</p>
                                <p className="text-[10px] text-neutral-500">{u.user_id}</p>
                            </div>
                            <div className="flex items-center gap-3 ml-2">
                                <div className="text-right">
                                    <p className="text-[10px] text-neutral-500 uppercase font-bold tracking-tighter">So'zlar</p>
                                    <p className="text-xs font-black text-amber-500">{u.words_count}</p>
                                </div>
                                <button
                                    onClick={() => handleDeleteUser(u.user_id)}
                                    className="p-2 text-neutral-600 hover:text-red-500 transition-colors btn-press"
                                    title="O'chirish"
                                >
                                    <Trash2 size={16} />
                                </button>
                            </div>
                        </div>
                    ))}
                    {filteredUsers.length === 0 && (
                        <p className="text-center py-10 text-xs text-neutral-600">Foydalanuvchilar topilmadi.</p>
                    )}
                </div>
            </div>
        </div>
    );
};

export default AdminView;
