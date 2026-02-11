import React, { useState, useEffect } from 'react';
import { Trophy, Crown, Medal, Loader2, Users } from 'lucide-react';

interface LeaderboardUser {
    rank: number;
    username: string;
    word_count: number;
    is_current_user: boolean;
}

interface LeaderboardViewProps {
    userId: number;
    apiBase: string;
}

const LeaderboardView: React.FC<LeaderboardViewProps> = ({ userId, apiBase }) => {
    const [topUsers, setTopUsers] = useState<LeaderboardUser[]>([]);
    const [currentUser, setCurrentUser] = useState<{ rank: number; word_count: number } | null>(null);
    const [totalUsers, setTotalUsers] = useState(0);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchLeaderboard();
    }, [userId]);

    const fetchLeaderboard = async () => {
        try {
            const res = await fetch(`${apiBase}/api/leaderboard?user_id=${userId}`);
            if (res.ok) {
                const data = await res.json();
                setTopUsers(data.top_users || []);
                setCurrentUser(data.current_user);
                setTotalUsers(data.total_users || 0);
            }
        } catch (err) {
            console.error("Leaderboard fetch error:", err);
        } finally {
            setLoading(false);
        }
    };

    const getRankIcon = (rank: number) => {
        if (rank === 1) return <Crown size={20} className="text-yellow-400" />;
        if (rank === 2) return <Medal size={20} className="text-gray-300" />;
        if (rank === 3) return <Medal size={20} className="text-amber-600" />;
        return <span className="text-sm font-bold text-neutral-500 w-5 text-center">{rank}</span>;
    };

    const getRankBg = (rank: number, isCurrentUser: boolean) => {
        if (isCurrentUser) return "bg-amber-500/20 border-amber-500/50";
        if (rank === 1) return "bg-yellow-500/10 border-yellow-500/30";
        if (rank === 2) return "bg-gray-400/10 border-gray-400/30";
        if (rank === 3) return "bg-amber-600/10 border-amber-600/30";
        return "bg-white/5 border-white/10";
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center min-h-[50vh]">
                <Loader2 className="animate-spin text-amber-500" size={32} />
            </div>
        );
    }

    return (
        <div className="space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
            {/* Header */}
            <div className="glass rounded-3xl p-5 text-center space-y-2">
                <div className="w-14 h-14 mx-auto bg-gradient-to-br from-amber-500 to-orange-500 rounded-full flex items-center justify-center">
                    <Trophy size={28} className="text-white" />
                </div>
                <h2 className="text-xl font-bold text-white">Reyting</h2>
                <p className="text-xs text-neutral-400">Eng ko'p so'z yodlagan foydalanuvchilar</p>
                <div className="flex items-center justify-center gap-2 text-sm text-neutral-500">
                    <Users size={14} />
                    <span>{totalUsers} foydalanuvchi</span>
                </div>
            </div>

            {/* Current User Rank (if not in top 50) */}
            {currentUser && currentUser.rank > 50 && (
                <div className="glass rounded-2xl p-4 border border-amber-500/30 bg-amber-500/10">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <span className="text-lg font-bold text-amber-500">#{currentUser.rank}</span>
                            <span className="text-white font-medium">Sizning o'rningiz</span>
                        </div>
                        <span className="text-sm text-neutral-400">{currentUser.word_count} so'z</span>
                    </div>
                </div>
            )}

            {/* Leaderboard List - Scrollable */}
            <div className="max-h-[60vh] overflow-y-auto space-y-2 pr-1 scrollbar-thin scrollbar-thumb-amber-500/30 scrollbar-track-transparent">
                {topUsers.length === 0 ? (
                    <div className="glass rounded-2xl p-10 text-center border-dashed border-white/10">
                        <Trophy className="mx-auto text-neutral-700 mb-3" size={32} />
                        <p className="text-sm text-neutral-500">Hali hech kim ro'yxatdan o'tmagan</p>
                    </div>
                ) : (
                    topUsers.map((user) => (
                        <div
                            key={user.rank}
                            className={`glass rounded-2xl p-4 flex items-center justify-between border transition-all ${getRankBg(user.rank, user.is_current_user)}`}
                        >
                            <div className="flex items-center gap-4">
                                <div className="w-8 flex justify-center">
                                    {getRankIcon(user.rank)}
                                </div>
                                <div>
                                    <p className={`font-bold ${user.is_current_user ? 'text-amber-500' : 'text-white'}`}>
                                        {user.username}
                                        {user.is_current_user && <span className="text-xs ml-2">(Siz)</span>}
                                    </p>
                                </div>
                            </div>
                            <div className="text-right">
                                <p className="text-lg font-bold text-white">{user.word_count}</p>
                                <p className="text-[10px] text-neutral-500 uppercase">so'z</p>
                            </div>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
};

export default LeaderboardView;
