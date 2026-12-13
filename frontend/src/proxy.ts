import { NextResponse, type NextRequest } from "next/server";

import { TOKEN_COOKIE } from "@/lib/api/session-cookie";

const AUTH_PAGES = ["/login", "/register"];

export function proxy(request: NextRequest) {
  const loggedIn = request.cookies.has(TOKEN_COOKIE);
  const { pathname } = request.nextUrl;
  const onAuthPage = AUTH_PAGES.includes(pathname);

  if (loggedIn && onAuthPage) {
    return NextResponse.redirect(new URL("/dashboard", request.url));
  }
  if (!loggedIn && !onAuthPage) {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: [
    "/",
    "/login",
    "/register",
    "/dashboard/:path*",
    "/communities/:path*",
    "/sessions/:path*",
    "/progress/:path*",
  ],
};
