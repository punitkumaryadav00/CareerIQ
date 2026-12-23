import { useEffect, useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Save, Plus, Trash2 } from 'lucide-react';
import { Badge, Button, Card, Input, Label, PageHeader, ProgressBar, Select, Textarea } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';
import type { ProjectItem, User, WorkExperienceItem, WorkMode } from '@/types';

export function ProfilePage() {
  const { user, setUser } = useAuthStore();
  const { pushToast } = useUiStore();
  const queryClient = useQueryClient();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [profilePicture, setProfilePicture] = useState(user?.profile_picture || '');
  const [headline, setHeadline] = useState(user?.headline || '');
  const [bio, setBio] = useState(user?.bio || '');
  const [category, setCategory] = useState<'student' | 'experienced'>(user?.user_category || 'student');
  const [degree, setDegree] = useState(user?.degree || '');
  const [university, setUniversity] = useState(user?.university || '');
  const [gradYear, setGradYear] = useState(user?.graduation_year ? String(user.graduation_year) : '');
  const [yearsExp, setYearsExp] = useState(String(user?.years_of_experience ?? 0));
  const [techSkills, setTechSkills] = useState((user?.technical_skills || []).join(', '));
  const [softSkills, setSoftSkills] = useState((user?.soft_skills || []).join(', '));
  const [certs, setCerts] = useState((user?.certifications || []).join(', '));
  const [prefRoles, setPrefRoles] = useState((user?.preferred_job_roles || []).join(', '));
  const [prefLocs, setPrefLocs] = useState((user?.preferred_locations || []).join(', '));
  const [salary, setSalary] = useState(user?.expected_salary ? String(user.expected_salary) : '');
  const [workMode, setWorkMode] = useState<WorkMode>(user?.work_mode_preference || 'remote');
  const [projects, setProjects] = useState<ProjectItem[]>(user?.projects || []);
  const [experience, setExperience] = useState<WorkExperienceItem[]>(user?.work_experience || []);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || '');
      setPhone(user.phone || '');
      setProfilePicture(user.profile_picture || '');
      setHeadline(user.headline || '');
      setBio(user.bio || '');
      setCategory(user.user_category || 'student');
      setDegree(user.degree || '');
      setUniversity(user.university || '');
      setGradYear(user.graduation_year ? String(user.graduation_year) : '');
      setYearsExp(String(user.years_of_experience ?? 0));
      setTechSkills((user.technical_skills || []).join(', '));
      setSoftSkills((user.soft_skills || []).join(', '));
      setCerts((user.certifications || []).join(', '));
      setPrefRoles((user.preferred_job_roles || []).join(', '));
      setPrefLocs((user.preferred_locations || []).join(', '));
      setSalary(user.expected_salary ? String(user.expected_salary) : '');
      setWorkMode(user.work_mode_preference || 'remote');
      setProjects(user.projects || []);
      setExperience(user.work_experience || []);
    }
  }, [user]);

  const toList = (str: string) => str.split(',').map((s) => s.trim()).filter(Boolean);

  const saveMutation = useMutation({
    mutationFn: () =>
      api.patch<User>('/profile', {
        full_name: fullName,
        phone: phone || null,
        profile_picture: profilePicture || null,
        headline: headline || null,
        bio: bio || '',
        user_category: category,
        degree: degree || null,
        education: degree || null,
        university: university || null,
        graduation_year: gradYear ? Number(gradYear) : null,
        years_of_experience: Number(yearsExp) || 0,
        technical_skills: toList(techSkills),
        soft_skills: toList(softSkills),
        certifications: toList(certs),
        preferred_job_roles: toList(prefRoles),
        preferred_locations: toList(prefLocs),
        expected_salary: salary ? Number(salary) : null,
        work_mode_preference: workMode,
        projects,
        work_experience: experience,
      }),
    onSuccess: (updated) => {
      setUser(updated);
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      queryClient.invalidateQueries({ queryKey: ['jobs-recommended'] });
      pushToast({ title: 'Profile saved!', description: 'Job match embeddings refreshed.', variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Update failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Career Profile"
        subtitle="A richer profile directly sharpens your semantic job recommendations and skill gap analyses."
        badge={<Badge variant="indigo">{user?.profile_completion ?? 0}% Complete</Badge>}
        action={
          <Button size="sm" loading={saveMutation.isPending} onClick={() => saveMutation.mutate()}>
            <Save className="h-4 w-4" /> Save Profile
          </Button>
        }
      />

      <Card>
        <ProgressBar value={user?.profile_completion ?? 0} className="mb-5" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div><Label>Full Name</Label><Input value={fullName} onChange={(e) => setFullName(e.target.value)} /></div>
          <div><Label>Phone</Label><Input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+1 (555) 000-0000" /></div>
          <div><Label>Profile Picture URL (optional)</Label><Input value={profilePicture} onChange={(e) => setProfilePicture(e.target.value)} placeholder="https://…" /></div>
          <div>
            <Label>Experience Category</Label>
            <Select value={category} onChange={(e) => setCategory(e.target.value as 'student' | 'experienced')}>
              <option value="student">Student / Fresher</option>
              <option value="experienced">Experienced Professional</option>
            </Select>
          </div>
          <div className="sm:col-span-2"><Label>Professional Headline</Label><Input value={headline} onChange={(e) => setHeadline(e.target.value)} /></div>
          <div><Label>Years of Experience</Label><Input type="number" step="0.5" min="0" value={yearsExp} onChange={(e) => setYearsExp(e.target.value)} /></div>
          <div className="sm:col-span-3"><Label>Bio / Summary</Label><Textarea rows={2} value={bio} onChange={(e) => setBio(e.target.value)} /></div>
        </div>
      </Card>

      <Card>
        <h2 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Education &amp; Preferences</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div><Label>Degree</Label><Input value={degree} onChange={(e) => setDegree(e.target.value)} placeholder="B.S. Computer Science" /></div>
          <div><Label>University</Label><Input value={university} onChange={(e) => setUniversity(e.target.value)} /></div>
          <div><Label>Graduation Year</Label><Input type="number" value={gradYear} onChange={(e) => setGradYear(e.target.value)} placeholder="2026" /></div>
          <div><Label>Preferred Roles (comma-separated)</Label><Input value={prefRoles} onChange={(e) => setPrefRoles(e.target.value)} placeholder="Full Stack Developer, Backend Engineer" /></div>
          <div><Label>Preferred Locations</Label><Input value={prefLocs} onChange={(e) => setPrefLocs(e.target.value)} placeholder="Remote, San Francisco" /></div>
          <div><Label>Expected Salary (USD/yr)</Label><Input type="number" value={salary} onChange={(e) => setSalary(e.target.value)} placeholder="85000" /></div>
          <div>
            <Label>Work Mode Preference</Label>
            <Select value={workMode} onChange={(e) => setWorkMode(e.target.value as WorkMode)}>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">On-site</option>
              <option value="any">Any</option>
            </Select>
          </div>
          <div className="sm:col-span-2"><Label>Certifications (comma-separated)</Label><Input value={certs} onChange={(e) => setCerts(e.target.value)} placeholder="AWS Cloud Practitioner, MongoDB Associate" /></div>
        </div>
      </Card>

      <Card>
        <h2 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Skills</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><Label>Technical Skills (comma-separated)</Label><Textarea rows={3} value={techSkills} onChange={(e) => setTechSkills(e.target.value)} placeholder="Python, React, TypeScript, SQL, Docker" /></div>
          <div><Label>Soft Skills (comma-separated)</Label><Textarea rows={3} value={softSkills} onChange={(e) => setSoftSkills(e.target.value)} placeholder="Communication, Leadership, Problem Solving" /></div>
        </div>
      </Card>

      <Card>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">Projects</h2>
          <Button size="sm" variant="outline" onClick={() => setProjects([...projects, { name: '', description: '', technologies: [], url: '' }])}>
            <Plus className="h-3.5 w-3.5" /> Add Project
          </Button>
        </div>
        <div className="space-y-3">
          {projects.map((p, idx) => (
            <div key={idx} className="grid gap-2.5 rounded-xl border border-slate-200/70 p-3 sm:grid-cols-12 dark:border-slate-800">
              <Input className="sm:col-span-3" placeholder="Project name" value={p.name} onChange={(e) => setProjects(projects.map((it, i) => i === idx ? { ...it, name: e.target.value } : it))} />
              <Input className="sm:col-span-4" placeholder="Short impact description" value={p.description || ''} onChange={(e) => setProjects(projects.map((it, i) => i === idx ? { ...it, description: e.target.value } : it))} />
              <Input className="sm:col-span-4" placeholder="Tech stack (comma-separated)" value={(p.technologies || []).join(', ')} onChange={(e) => setProjects(projects.map((it, i) => i === idx ? { ...it, technologies: toList(e.target.value) } : it))} />
              <Button size="sm" variant="ghost" className="sm:col-span-1 hover:text-rose-500" onClick={() => setProjects(projects.filter((_, i) => i !== idx))}><Trash2 className="h-4 w-4" /></Button>
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">Work Experience / Internships</h2>
          <Button size="sm" variant="outline" onClick={() => setExperience([...experience, { title: '', company: '', start_date: '', end_date: 'Present', description: '' }])}>
            <Plus className="h-3.5 w-3.5" /> Add Role
          </Button>
        </div>
        <div className="space-y-3">
          {experience.map((ex, idx) => (
            <div key={idx} className="grid gap-2.5 rounded-xl border border-slate-200/70 p-3 sm:grid-cols-12 dark:border-slate-800">
              <Input className="sm:col-span-3" placeholder="Title" value={ex.title} onChange={(e) => setExperience(experience.map((it, i) => i === idx ? { ...it, title: e.target.value } : it))} />
              <Input className="sm:col-span-3" placeholder="Company" value={ex.company} onChange={(e) => setExperience(experience.map((it, i) => i === idx ? { ...it, company: e.target.value } : it))} />
              <Input className="sm:col-span-2" placeholder="Start" value={ex.start_date} onChange={(e) => setExperience(experience.map((it, i) => i === idx ? { ...it, start_date: e.target.value } : it))} />
              <Input className="sm:col-span-3" placeholder="Impact summary" value={ex.description || ''} onChange={(e) => setExperience(experience.map((it, i) => i === idx ? { ...it, description: e.target.value } : it))} />
              <Button size="sm" variant="ghost" className="sm:col-span-1 hover:text-rose-500" onClick={() => setExperience(experience.filter((_, i) => i !== idx))}><Trash2 className="h-4 w-4" /></Button>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
