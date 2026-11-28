// Kiểu dữ liệu cổng mạng xã hội mô phỏng, khớp apps/backend/app/schemas/social.py.
// Không có loại tài khoản (bot, báo…) hay nhãn thật/giả: người dùng cổng không thấy đáp án.

export interface Profile {
  user_id: string;
  handle: string | null;
  display_name: string | null;
  verified: boolean;
  lang: string | null;
  n_followers: number;
  n_following: number;
  followed: boolean;
  is_me: boolean;
}

export interface Post {
  news_id: string;
  lang: "vi" | "en";
  title: string;
  body: string | null;
  created_at: string | null;
  author: Profile;
  member_post: boolean;
  n_reposts: number;
  n_likes: number;
  liked: boolean;
  reposted: boolean;
  reposted_by: Profile | null;
  running: boolean;
  correction_after_h: number | null;
  correction_by: Profile | null;
  /** Model thấy cây lan truyền bất thường (điểm vượt ngưỡng); cổng không nhận con số điểm. */
  flagged: boolean;
  simulated: boolean;
}

export interface Repost {
  account: Profile;
  parent: Profile | null;
  t_h: number;
}

export interface PostDetail extends Post {
  reposts: Repost[];
}

export interface Timeline {
  items: Post[];
}

export interface UserPage {
  profile: Profile;
  posts: Post[];
}

export interface Sidebar {
  trending: Post[];
  suggestions: Profile[];
}

export interface SocialMe {
  profile: Profile | null;
  sim_ready: boolean;
}

export interface Toggle {
  on: boolean;
  count: number;
}

/** Màu nền ảnh đại diện theo handle (cố định cho mỗi tài khoản, không dùng tông tím). */
const AVATAR_COLORS = ["#0a6fb0", "#007a5a", "#b54708", "#b42318", "#1f6f43", "#155eef", "#9e3b00"];

export function avatarColor(key: string | null | undefined): string {
  const s = key ?? "";
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
  return AVATAR_COLORS[h % AVATAR_COLORS.length];
}
