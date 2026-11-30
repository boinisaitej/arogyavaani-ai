import { NextRequest, NextResponse } from 'next/server';

export const dynamic = 'force-dynamic';
export const maxDuration = 60;

const BACKEND_URL =
  process.env.BACKEND_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://127.0.0.1:8000';

async function proxyRequest(
  req: NextRequest,
  context: { params: { path: string[] } }
) {
  const path = context.params.path.join('/');
  const search = req.nextUrl.search || '';
  const targetUrl = `${BACKEND_URL.replace(/\/$/, '')}/api/${path}${search}`;

  const headers = new Headers();
  const contentType = req.headers.get('content-type');
  if (contentType) {
    headers.set('content-type', contentType);
  }

  let body: ArrayBuffer | undefined;
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    body = await req.arrayBuffer();
  }

  try {
    const upstream = await fetch(targetUrl, {
      method: req.method,
      headers,
      body,
      cache: 'no-store',
    });

    const respHeaders = new Headers();
    const upstreamType = upstream.headers.get('content-type');
    if (upstreamType) respHeaders.set('content-type', upstreamType);
    const disposition = upstream.headers.get('content-disposition');
    if (disposition) respHeaders.set('content-disposition', disposition);

    const data = await upstream.arrayBuffer();
    return new NextResponse(data, {
      status: upstream.status,
      headers: respHeaders,
    });
  } catch (err) {
    return NextResponse.json(
      {
        error: 'Backend service unavailable',
        target: targetUrl,
        detail: err instanceof Error ? err.message : 'Connection failed',
      },
      { status: 502 }
    );
  }
}

export async function GET(req: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(req, context);
}

export async function POST(req: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(req, context);
}

export async function PUT(req: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(req, context);
}

export async function DELETE(req: NextRequest, context: { params: { path: string[] } }) {
  return proxyRequest(req, context);
}
