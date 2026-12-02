import { ArrowLeft } from "lucide-react";
import { useEffect, useMemo } from "react";
import { useLocation, useParams } from "react-router";

import { SCENARIO_LABEL } from "@/components/analysis/labels";
import { SampleDataBadge } from "@/components/feedback/badges";
import { Disclaimer } from "@/components/feedback/notices";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { extractHeadings } from "@/components/knowledge/headings";
import { MarkdownBody } from "@/components/knowledge/markdown-body";
import { KNOWLEDGE_SAMPLE_NOTE, KNOWLEDGE_TOPIC_NOTE } from "@/components/knowledge/notes";
import { Tag } from "@/components/outbreaks/tag";
import { AnchorLink } from "@/components/ui/anchor-link";
import { ButtonLink } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/layout";
import { cn } from "@/lib/cn";
import { useKnowledgeTopic, type KnowledgeTopic } from "@/services/queries";

const BackLink = () => (
  <ButtonLink to="/kien-thuc" variant="ghost" className="-ml-3">
    <ArrowLeft aria-hidden className="size-4" />
    Quay lại Thư viện kiến thức
  </ButtonLink>
);

function TopicView({ topic }: { topic: KnowledgeTopic }) {
  const { hash } = useLocation();
  const headings = useMemo(() => extractHeadings(topic.body_markdown), [topic.body_markdown]);

  // Mở thẳng đường dẫn có hash (ví dụ /kien-thuc/phishing#muc-cach-xac-minh): cuộn tới mục đó sau khi
  // nội dung đã render. ScrollRestoration đặt cuộn thủ công nên trình duyệt không tự làm việc này.
  useEffect(() => {
    let id: string;
    try {
      id = decodeURIComponent(hash.slice(1));
    } catch {
      return;
    }
    if (id) document.getElementById(id)?.scrollIntoView({ block: "start" });
  }, [hash, topic.slug]);

  return (
    <>
      <PageHeader eyebrow="Kiến thức" title={topic.title} description={topic.summary} />

      <div className="flex flex-wrap items-center gap-2">
        <Tag>{SCENARIO_LABEL[topic.scenario_family]}</Tag>
        {topic.is_sample ? <SampleDataBadge /> : null}
      </div>

      <div className="grid gap-8 lg:grid-cols-[240px_minmax(0,1fr)] lg:gap-14">
        {headings.length > 1 ? (
          <nav aria-label="Mục lục bài viết" className="lg:order-first">
            <ol className="space-y-1 border-l border-line text-body-sm lg:sticky lg:top-24">
              {headings.map((heading) => (
                <li key={heading.id}>
                  <AnchorLink
                    targetId={heading.id}
                    className={cn(
                      "-ml-px block rounded-sm border-l border-transparent py-1 pl-4 text-muted hover:border-brand-pink hover:text-fg",
                      heading.level === 3 && "pl-8",
                    )}
                  >
                    {heading.text}
                  </AnchorLink>
                </li>
              ))}
            </ol>
          </nav>
        ) : null}

        <div className="min-w-0">
          <article className="max-w-[70ch]" aria-label={topic.title}>
            <MarkdownBody markdown={topic.body_markdown} headings={headings} />
          </article>

          <div className="mt-12 max-w-[70ch] space-y-2 border-t border-line pt-6">
            <Disclaimer>{KNOWLEDGE_TOPIC_NOTE}</Disclaimer>
            {topic.is_sample ? <Disclaimer>{KNOWLEDGE_SAMPLE_NOTE}</Disclaimer> : null}
          </div>
        </div>
      </div>
    </>
  );
}

export function KnowledgeTopicPage() {
  const { slug } = useParams();
  const topic = useKnowledgeTopic(slug);

  let content;
  if (topic.isPending) {
    content = (
      <>
        <PageHeader eyebrow="Kiến thức" title="Bài hướng dẫn" />
        <LoadingState title="Đang tải bài viết…" />
      </>
    );
  } else if (topic.isError) {
    // 404: slug không có. 422: slug sai định dạng, với người đọc cũng là "không có bài này".
    const notFound = topic.error.status === 404 || topic.error.status === 422;
    content = (
      <>
        <PageHeader eyebrow="Kiến thức" title="Bài hướng dẫn" />
        {notFound ? (
          <EmptyState
            title="Không tìm thấy bài viết"
            description="Bài viết này không tồn tại hoặc đã được gỡ. Bạn có thể quay lại thư viện để chọn bài khác."
            action={
              <ButtonLink to="/kien-thuc" variant="secondary">
                Về Thư viện kiến thức
              </ButtonLink>
            }
          />
        ) : (
          <ErrorState
            title="Không tải được bài viết"
            description={topic.error.message}
            onRetry={() => void topic.refetch()}
          />
        )}
      </>
    );
  } else {
    content = <TopicView topic={topic.data} />;
  }

  return (
    <div className="space-y-8">
      <BackLink />
      {content}
    </div>
  );
}
